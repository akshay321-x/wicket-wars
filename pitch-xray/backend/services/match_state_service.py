from typing import Any

from services.persistent_prediction_service import (
    DatabasePredictionService,
)


class MatchStateError(Exception):
    """Raised when match-state processing is invalid."""


class MatchStateService:
    LIVE_STATUSES = {
        "1st innings",
        "2nd innings",
        "live",
        "in progress",
    }

    BREAK_STATUSES = {
        "innings break",
        "break",
    }

    FINISHED_STATUSES = {
        "finished",
        "complete",
        "completed",
        "abandoned",
        "cancelled",
        "canceled",
        "no result",
    }

    NOT_STARTED_STATUSES = {
        "ns",
        "not started",
        "scheduled",
        "upcoming",
    }

    def __init__(self, prediction_service=None):
        self.prediction_service = (
            prediction_service or DatabasePredictionService()
        )

        self.fixture_id = None
        self.current_innings = None
        self.legal_balls_seen = 0

        self.processed_delivery_ids = set()
        self.active_round = None
        self.initialized = False

        self.match_status = "UNKNOWN"
        self.match_phase = "UNKNOWN"

    @classmethod
    def _get_match_phase(cls, fixture):
        status = str(fixture.get("status", "")).strip().lower()

        if status in cls.LIVE_STATUSES:
            return "LIVE"

        if status in cls.BREAK_STATUSES:
            return "INNINGS_BREAK"

        if status in cls.FINISHED_STATUSES:
            return "FINISHED"

        if status in cls.NOT_STARTED_STATUSES:
            return "NOT_STARTED"

        return "UNKNOWN"

    @staticmethod
    def _validate_fixture(data):
        if not isinstance(data, dict):
            raise MatchStateError("Invalid normalized fixture.")

        fixture = data.get("fixture")

        if not isinstance(fixture, dict):
            raise MatchStateError("Fixture metadata is missing.")

        if not fixture.get("id"):
            raise MatchStateError("Fixture ID is missing.")

        if not isinstance(data.get("deliveries"), list):
            raise MatchStateError("Fixture deliveries must be a list.")

    @staticmethod
    def _delivery_id(delivery):
        delivery_id = delivery.get("id")

        if delivery_id is None:
            raise MatchStateError("Delivery ID is missing.")

        try:
            return int(delivery_id)
        except (TypeError, ValueError):
            raise MatchStateError(
                f"Invalid provider delivery ID: {delivery_id}"
            )

    @staticmethod
    def _delivery_order_key(delivery):
        """
        Sort by innings, over and ball.

        Sportmonks over indexes are zero-based. The sort order is
        chronological; it does not change the displayed over notation.
        """
        innings = int(delivery.get("innings") or 0)
        over_ball = str(delivery.get("over_ball") or "0.0")

        try:
            parts = over_ball.split(".")
            over_number = int(parts[0])
            ball_number = int(parts[1]) if len(parts) > 1 else 0
        except (TypeError, ValueError):
            over_number = 0
            ball_number = 0

        return innings, over_number, ball_number

    def _sorted_deliveries(self, deliveries):
        # Python's sort is stable, preserving provider order for deliveries
        # that share the same over/ball notation.
        return sorted(deliveries, key=self._delivery_order_key)

    def _expire_active_round(self):
        if (
            self.active_round is not None
            and self.active_round.status == "OPEN"
        ):
            self.prediction_service.expire_round(
                self.active_round.id
            )
            self.active_round.status = "EXPIRED"

    def _open_next_round(self):
        if self.match_phase != "LIVE":
            return None

        if self.fixture_id is None or self.current_innings is None:
            return None

        self.active_round = self.prediction_service.open_round(
            fixture_id=self.fixture_id,
            innings=self.current_innings,
            target_sequence=self.legal_balls_seen + 1,
        )

        return self.active_round

    def initialize_from_snapshot(
        self,
        data: dict[str, Any],
        allow_historical: bool = False,
    ):
        self._validate_fixture(data)

        if self.initialized:
            raise MatchStateError("Match state is already initialized.")

        fixture = data["fixture"]

        if (
            fixture.get("data_mode") != "live"
            and not allow_historical
        ):
            raise MatchStateError(
                "Historical fixture cannot start a live prediction session."
            )

        self.fixture_id = int(fixture["id"])
        self.match_status = str(fixture.get("status", "Unknown"))
        self.match_phase = self._get_match_phase(fixture)

        deliveries = self._sorted_deliveries(data["deliveries"])

        # Existing deliveries are historical context. Users cannot predict
        # a delivery that has already happened.
        for delivery in deliveries:
            self.processed_delivery_ids.add(
                self._delivery_id(delivery)
            )

        if deliveries:
            self.current_innings = int(deliveries[-1]["innings"])

            self.legal_balls_seen = sum(
                1
                for delivery in deliveries
                if int(delivery["innings"]) == self.current_innings
                and delivery.get("is_legal", False)
            )

        self.initialized = True

        self._open_next_round()

        return self.get_state()

    def submit_prediction(self, user_id: int, choice: str):
        if not self.initialized:
            raise MatchStateError("Match state is not initialized.")

        if self.match_phase != "LIVE":
            raise MatchStateError(
                "Predictions are unavailable because the match is not live."
            )

        if self.active_round is None:
            raise MatchStateError("No active prediction round.")

        if self.active_round.status != "OPEN":
            raise MatchStateError("The active prediction round is closed.")

        return self.prediction_service.submit_prediction(
            round_id=self.active_round.id,
            user_id=user_id,
            choice=choice,
        )

    def process_snapshot(
        self,
        data: dict[str, Any],
        allow_historical: bool = False,
    ):
        self._validate_fixture(data)

        if not self.initialized:
            raise MatchStateError("Initialize match state first.")

        fixture = data["fixture"]

        if int(fixture["id"]) != self.fixture_id:
            raise MatchStateError("Snapshot belongs to another fixture.")

        if (
            fixture.get("data_mode") != "live"
            and not allow_historical
        ):
            raise MatchStateError("Fixture is not confirmed live.")

        self.match_status = str(fixture.get("status", "Unknown"))
        self.match_phase = self._get_match_phase(fixture)

        if self.match_phase != "LIVE":
            self._expire_active_round()

            return {
                "new_deliveries": 0,
                "settlements": [],
                "game_status": self.match_phase,
                "state": self.get_state(),
            }

        ordered_deliveries = self._sorted_deliveries(
            data["deliveries"]
        )

        new_deliveries = [
            delivery
            for delivery in ordered_deliveries
            if self._delivery_id(delivery)
            not in self.processed_delivery_ids
        ]

        if not new_deliveries:
            if (
                self.active_round is None
                or self.active_round.status != "OPEN"
            ):
                self._open_next_round()

            return {
                "new_deliveries": 0,
                "settlements": [],
                "game_status": self.match_phase,
                "state": self.get_state(),
            }

        settlements = []

        for delivery in new_deliveries:
            delivery_id = self._delivery_id(delivery)
            delivery_innings = int(delivery["innings"])

            self.processed_delivery_ids.add(delivery_id)

            # A new innings starts a new legal-ball sequence. Do not open
            # a round for a delivery that has already happened.
            if delivery_innings != self.current_innings:
                self._expire_active_round()

                self.current_innings = delivery_innings
                self.legal_balls_seen = 0

            if not delivery.get("is_legal", False):
                continue

            delivery_sequence = self.legal_balls_seen + 1

            if (
                self.active_round is not None
                and self.active_round.status == "OPEN"
                and self.active_round.target_sequence == delivery_sequence
            ):
                result = self.prediction_service.settle_round(
                    round_id=self.active_round.id,
                    delivery=delivery,
                    delivery_sequence=delivery_sequence,
                )

                settlements.append(result)

                if result.get("settled"):
                    self.active_round.status = "SETTLED"

            self.legal_balls_seen += 1

            # If a prediction round was still open after this delivery,
            # it is now too late to submit a prediction for that ball.
            if (
                self.active_round is not None
                and self.active_round.status == "OPEN"
                and self.active_round.target_sequence <= self.legal_balls_seen
            ):
                self.prediction_service.expire_round(
                    self.active_round.id
                )
                self.active_round.status = "EXPIRED"

        # Only open a round for the next ball that has not arrived yet.
        if (
            self.active_round is None
            or self.active_round.status != "OPEN"
        ):
            self._open_next_round()

        return {
            "new_deliveries": len(new_deliveries),
            "settlements": settlements,
            "game_status": self.match_phase,
            "state": self.get_state(),
        }

    def get_state(self):
        return {
            "fixture_id": self.fixture_id,
            "match_status": self.match_status,
            "match_phase": self.match_phase,
            "current_innings": self.current_innings,
            "legal_balls_seen": self.legal_balls_seen,
            "next_prediction_sequence": self.legal_balls_seen + 1,
            "active_round_id": (
                self.active_round.id if self.active_round else None
            ),
            "active_round_status": (
                self.active_round.status if self.active_round else None
            ),
            "processed_deliveries": len(self.processed_delivery_ids),
        }