from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from database.mysql import SessionLocal
from database.models import (
    Match,
    Delivery,
    PredictionRound,
    Prediction,
    ScoreLedger,
)
from services.prediction_service import (
    PREDICTION_OUTCOMES,
    POINTS_PER_CORRECT_PREDICTION,
    classify_delivery,
)


@dataclass
class PersistentRound:
    id: str
    status: str
    target_sequence: int


class DatabasePredictionService:
    """MySQL-backed prediction rounds, submissions and scoring."""

    def open_round(self, fixture_id: int, innings: int, target_sequence: int):
        with SessionLocal() as db:
            match = db.scalar(
                select(Match).where(Match.fixture_id == int(fixture_id))
            )

            if match is None:
                raise ValueError(
                    f"Fixture {fixture_id} has not been synced to MySQL."
                )

            existing = db.scalar(
                select(PredictionRound).where(
                    PredictionRound.match_id == match.id,
                    PredictionRound.innings_number == int(innings),
                    PredictionRound.target_legal_ball == int(target_sequence),
                )
            )

            if existing is not None:
                return PersistentRound(
                    id=existing.round_uuid,
                    status=existing.status,
                    target_sequence=existing.target_legal_ball,
                )

            round_uuid = str(uuid4())

            new_round = PredictionRound(
                round_uuid=round_uuid,
                match_id=match.id,
                innings_number=int(innings),
                target_legal_ball=int(target_sequence),
                status="OPEN",
                opened_at=datetime.utcnow(),
            )

            db.add(new_round)

            try:
                db.commit()
                db.refresh(new_round)
            except IntegrityError:
                # Another poller/request may have created this same round.
                db.rollback()

                existing = db.scalar(
                    select(PredictionRound).where(
                        PredictionRound.match_id == match.id,
                        PredictionRound.innings_number == int(innings),
                        PredictionRound.target_legal_ball == int(target_sequence),
                    )
                )

                if existing is None:
                    raise

                return PersistentRound(
                    id=existing.round_uuid,
                    status=existing.status,
                    target_sequence=existing.target_legal_ball,
                )

            return PersistentRound(
                id=new_round.round_uuid,
                status=new_round.status,
                target_sequence=new_round.target_legal_ball,
            )

    def submit_prediction(self, round_id: str, user_id: int, choice: str):
        choice = str(choice).upper().strip()

        if choice not in PREDICTION_OUTCOMES:
            raise ValueError(f"Invalid prediction choice: {choice}")

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise ValueError("A valid user ID is required.")

        with SessionLocal() as db:
            prediction_round = db.scalar(
                select(PredictionRound)
                .where(PredictionRound.round_uuid == str(round_id))
                .with_for_update()
            )

            if prediction_round is None:
                raise ValueError("Prediction round not found.")

            if prediction_round.status != "OPEN":
                raise ValueError("This prediction round is closed.")

            existing = db.scalar(
                select(Prediction).where(
                    Prediction.round_id == prediction_round.id,
                    Prediction.user_id == user_id,
                )
            )

            if existing is not None:
                raise ValueError("You have already predicted in this round.")

            prediction = Prediction(
                round_id=prediction_round.id,
                user_id=user_id,
                choice=choice,
                submitted_at=datetime.utcnow(),
                locked_at=datetime.utcnow(),
            )

            db.add(prediction)

            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise ValueError(
                    "You have already predicted in this round."
                )

            return {
                "success": True,
                "round_id": str(round_id),
                "user_id": user_id,
                "choice": choice,
                "status": "LOCKED",
            }

    def settle_round(
        self,
        round_id: str,
        delivery: dict,
        delivery_sequence: int,
    ):
        outcome = classify_delivery(delivery)

        # Illegal deliveries do not settle a legal-ball prediction round.
        if outcome is None:
            return {
                "settled": False,
                "reason": "illegal_delivery",
                "round_id": str(round_id),
            }

        provider_delivery_id = delivery.get("id")

        if provider_delivery_id is None:
            raise ValueError("Delivery provider ID is missing.")

        with SessionLocal() as db:
            prediction_round = db.scalar(
                select(PredictionRound)
                .where(PredictionRound.round_uuid == str(round_id))
                .with_for_update()
            )

            if prediction_round is None:
                raise ValueError("Prediction round not found.")

            if prediction_round.status == "SETTLED":
                return {
                    "settled": True,
                    "already_settled": True,
                    "round_id": str(round_id),
                    "actual_outcome": prediction_round.actual_outcome,
                }

            if prediction_round.status != "OPEN":
                return {
                    "settled": False,
                    "reason": "round_not_open",
                    "round_id": str(round_id),
                }

            if prediction_round.target_legal_ball != int(delivery_sequence):
                raise ValueError(
                    "Delivery sequence does not match prediction round."
                )

            stored_delivery = db.scalar(
                select(Delivery).where(
                    Delivery.match_id == prediction_round.match_id,
                    Delivery.provider_delivery_id == str(provider_delivery_id),
                )
            )

            if stored_delivery is None:
                raise ValueError(
                    "Delivery must be synced to MySQL before settlement."
                )

            if stored_delivery.innings_number != prediction_round.innings_number:
                raise ValueError("Delivery belongs to a different innings.")

            if not stored_delivery.is_legal:
                raise ValueError("Cannot settle a round with an illegal delivery.")

            predictions = list(
                db.scalars(
                    select(Prediction).where(
                        Prediction.round_id == prediction_round.id
                    )
                ).all()
            )

            prediction_round.actual_outcome = outcome
            prediction_round.settled_delivery_id = stored_delivery.id
            prediction_round.status = "SETTLED"
            prediction_round.settled_at = datetime.utcnow()

            correct_count = 0
            points_awarded = 0

            for prediction in predictions:
                is_correct = prediction.choice == outcome
                awarded = (
                    POINTS_PER_CORRECT_PREDICTION if is_correct else 0
                )

                prediction.is_correct = is_correct
                prediction.points_awarded = awarded

                if is_correct:
                    correct_count += 1
                    points_awarded += awarded

                    db.add(
                        ScoreLedger(
                            user_id=prediction.user_id,
                            round_id=prediction_round.id,
                            points_delta=awarded,
                            reason="PREDICTION_CORRECT",
                            created_at=datetime.utcnow(),
                        )
                    )

            db.commit()

            return {
                "settled": True,
                "round_id": str(round_id),
                "delivery_id": str(provider_delivery_id),
                "delivery_sequence": int(delivery_sequence),
                "actual_outcome": outcome,
                "predictions_count": len(predictions),
                "correct_predictions": correct_count,
                "points_awarded": points_awarded,
            }

    def expire_round(self, round_id: str):
        with SessionLocal() as db:
            prediction_round = db.scalar(
                select(PredictionRound)
                .where(PredictionRound.round_uuid == str(round_id))
                .with_for_update()
            )

            if prediction_round is None:
                return False

            if prediction_round.status != "OPEN":
                return False

            prediction_round.status = "EXPIRED"
            db.commit()
            return True

    def get_user_points(self, user_id: int) -> int:
        with SessionLocal() as db:
            total = db.scalar(
                select(func.coalesce(func.sum(ScoreLedger.points_delta), 0))
                .where(ScoreLedger.user_id == int(user_id))
            )

            return int(total or 0)

    def get_user_round_history(self, user_id: int, limit: int = 50):
        with SessionLocal() as db:
            rows = db.execute(
                select(
                    PredictionRound.round_uuid,
                    PredictionRound.innings_number,
                    PredictionRound.target_legal_ball,
                    PredictionRound.actual_outcome,
                    PredictionRound.status,
                    Prediction.choice,
                    Prediction.is_correct,
                    Prediction.points_awarded,
                )
                .join(
                    Prediction,
                    Prediction.round_id == PredictionRound.id,
                )
                .where(Prediction.user_id == int(user_id))
                .order_by(Prediction.submitted_at.desc())
                .limit(max(1, min(int(limit), 100)))
            ).all()

            return [
                {
                    "round_id": row.round_uuid,
                    "innings": row.innings_number,
                    "target_legal_ball": row.target_legal_ball,
                    "choice": row.choice,
                    "actual_outcome": row.actual_outcome,
                    "is_correct": row.is_correct,
                    "points_awarded": row.points_awarded,
                    "status": row.status,
                }
                for row in rows
            ]