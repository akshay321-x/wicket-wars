
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


PREDICTION_OUTCOMES = {
    "DOT": "Dot Ball",
    "RUNS": "1–3 Runs",
    "FOUR": "Four",
    "SIX": "Six",
    "WICKET": "Wicket",
}

POINTS_PER_CORRECT_PREDICTION = 10


class PredictionError(Exception):
    """Raised when a prediction operation is invalid."""


def classify_delivery(delivery: dict[str, Any]) -> str | None:
    """Classify a completed legal delivery."""

    if not delivery.get("is_legal", False):
        return None

    if delivery.get("is_wicket", False):
        return "WICKET"

    if delivery.get("is_six", False):
        return "SIX"

    if delivery.get("is_four", False):
        return "FOUR"

    runs = delivery.get("runs", {}).get("total", 0)

    if runs == 0:
        return "DOT"

    return "RUNS"


def get_prediction_options() -> list[dict[str, str]]:
    return [
        {"id": key, "label": label}
        for key, label in PREDICTION_OUTCOMES.items()
    ]


@dataclass
class Prediction:
    user_id: str
    choice: str
    locked: bool = True
    is_correct: bool | None = None
    points_awarded: int = 0


@dataclass
class PredictionRound:
    id: str
    fixture_id: int
    innings: int
    target_sequence: int
    status: str = "OPEN"
    predictions: dict[str, Prediction] = field(default_factory=dict)
    actual_outcome: str | None = None


class PredictionService:
    """
    In-memory prediction engine for the first prototype.

    A round targets a specific delivery sequence in an innings.
    Submitting a prediction locks it immediately.
    """

    def __init__(self):
        self.rounds: dict[str, PredictionRound] = {}
        self.user_points: dict[str, int] = {}

    def open_round(
        self,
        fixture_id: int,
        innings: int,
        target_sequence: int,
    ) -> PredictionRound:

        if fixture_id <= 0 or innings <= 0 or target_sequence <= 0:
            raise PredictionError("Fixture, innings and sequence must be positive.")

        for existing in self.rounds.values():
            if (
                existing.fixture_id == fixture_id
                and existing.innings == innings
                and existing.target_sequence == target_sequence
            ):
                return existing

        prediction_round = PredictionRound(
            id=str(uuid4()),
            fixture_id=fixture_id,
            innings=innings,
            target_sequence=target_sequence,
        )

        self.rounds[prediction_round.id] = prediction_round
        return prediction_round

    def submit_prediction(
        self,
        round_id: str,
        user_id: str,
        choice: str,
    ) -> Prediction:

        prediction_round = self._get_round(round_id)

        if prediction_round.status != "OPEN":
            raise PredictionError("This prediction round is no longer open.")

        if not user_id.strip():
            raise PredictionError("User ID cannot be empty.")

        if choice not in PREDICTION_OUTCOMES:
            raise PredictionError("Invalid prediction choice.")

        if user_id in prediction_round.predictions:
            raise PredictionError("You have already submitted a prediction.")

        prediction = Prediction(
            user_id=user_id,
            choice=choice,
            locked=True,
        )

        prediction_round.predictions[user_id] = prediction
        return prediction

    def settle_round(
        self,
        round_id: str,
        delivery: dict[str, Any],
        delivery_sequence: int,
    ) -> dict[str, Any]:

        prediction_round = self._get_round(round_id)

        if prediction_round.status == "SETTLED":
            raise PredictionError("This round has already been settled.")

        if prediction_round.status != "OPEN":
            raise PredictionError("This round cannot be settled.")

        if delivery.get("fixture_id") != prediction_round.fixture_id:
            raise PredictionError("Delivery belongs to another fixture.")

        if delivery.get("innings") != prediction_round.innings:
            raise PredictionError("Delivery belongs to another innings.")

        if delivery_sequence != prediction_round.target_sequence:
            raise PredictionError("Delivery sequence does not match this round.")

        actual_outcome = classify_delivery(delivery)

        if actual_outcome is None:
            raise PredictionError("Illegal deliveries cannot settle a prediction round.")

        results = []

        for prediction in prediction_round.predictions.values():
            prediction.is_correct = prediction.choice == actual_outcome

            if prediction.is_correct:
                prediction.points_awarded = POINTS_PER_CORRECT_PREDICTION
                self.user_points[prediction.user_id] = (
                    self.user_points.get(prediction.user_id, 0)
                    + prediction.points_awarded
                )

            results.append({
                "user_id": prediction.user_id,
                "prediction": prediction.choice,
                "actual_outcome": actual_outcome,
                "is_correct": prediction.is_correct,
                "points_awarded": prediction.points_awarded,
            })

        prediction_round.actual_outcome = actual_outcome
        prediction_round.status = "SETTLED"

        return {
            "round_id": round_id,
            "status": prediction_round.status,
            "actual_outcome": actual_outcome,
            "results": results,
        }

    def get_user_points(self, user_id: str) -> int:
        return self.user_points.get(user_id, 0)

    def _get_round(self, round_id: str) -> PredictionRound:
        prediction_round = self.rounds.get(round_id)

        if prediction_round is None:
            raise PredictionError("Prediction round not found.")

        return prediction_round
    