from threading import RLock

from sqlalchemy import select, func

from database.mysql import SessionLocal
from database.models import (
    Match,
    Delivery,
    User,
    DemoPrediction,
    DemoScoreLedger,
)


DEMO_FIXTURE_ID = 72065
DEMO_POINTS_PER_CORRECT = 10

VALID_CHOICES = {"DOT", "RUNS", "FOUR", "SIX", "WICKET"}

_sessions = {}
_sessions_lock = RLock()


def _delivery_order(delivery):
    """Sort deliveries by innings, over, ball, then database ID."""
    notation = str(delivery.over_ball or "0.0")

    try:
        over_part, ball_part = notation.split(".", 1)
        over_number = int(over_part)
        ball_number = int(ball_part)
    except (ValueError, AttributeError):
        over_number, ball_number = 0, 0

    return (
        delivery.innings_number,
        over_number,
        ball_number,
        delivery.id,
    )


def _format_delivery(delivery):
    """Convert a database Delivery model into an API-friendly dictionary."""
    raw = delivery.raw_data or {}

    return {
        "id": str(delivery.provider_delivery_id),
        "innings": delivery.innings_number,
        "over_ball": delivery.over_ball,
        "batter": delivery.batter_name,
        "bowler": delivery.bowler_name,
        "batter_id": delivery.batter_id,
        "bowler_id": delivery.bowler_id,
        "runs": {
            "total": delivery.total_runs,
            "raw": delivery.runs_raw,
            "byes": delivery.byes,
            "leg_byes": delivery.leg_byes,
        },
        "is_legal": delivery.is_legal,
        "is_wicket": delivery.is_wicket,
        "is_four": delivery.is_four,
        "is_six": delivery.is_six,
        "dismissal_type": delivery.dismissal_type,
        "extras": raw.get("extras", {}),
    }


def _build_visual_metadata(fixture_data):
    """Extract verified team and player visuals from Sportmonks fixture data."""
    fixture_data = fixture_data or {}

    localteam = fixture_data.get("localteam") or {}
    visitorteam = fixture_data.get("visitorteam") or {}

    teams = {}

    for team in (localteam, visitorteam):
        team_id = team.get("id")
        if team_id is None:
            continue

        teams[str(team_id)] = {
            "id": team_id,
            "name": team.get("name"),
            "code": team.get("code"),
            "logo_url": team.get("image_path"),
        }

    players = {}

    for player in fixture_data.get("lineup") or []:
        player_id = player.get("id")
        if player_id is None:
            continue

        lineup_info = player.get("lineup") or {}
        image_path = player.get("image_path")

        # Sportmonks uses placeholder.png when a real portrait is unavailable.
        if image_path and image_path.rstrip("/").endswith("placeholder.png"):
            image_path = None

        players[str(player_id)] = {
            "id": player_id,
            "name": player.get("fullname"),
            "image_url": image_path,
            "country_id": player.get("country_id"),
            "team_id": lineup_info.get("team_id"),
            "is_captain": bool(lineup_info.get("captain")),
            "is_wicketkeeper": bool(lineup_info.get("wicketkeeper")),
        }

    return {
        "teams": teams,
        "players": players,
    }


def _classify_delivery(delivery):
    """Classify a legal delivery for prediction settlement."""
    if not delivery["is_legal"]:
        return None

    if delivery["is_wicket"]:
        return "WICKET"

    if delivery["is_six"]:
        return "SIX"

    if delivery["is_four"]:
        return "FOUR"

    if delivery["runs"]["total"] == 0:
        return "DOT"

    return "RUNS"


class DemoReplayService:
    def _load_deliveries(self, fixture_id, fixture_data=None):
        visual_metadata = _build_visual_metadata(fixture_data)

        with SessionLocal() as db:
            match = db.scalar(
                select(Match).where(Match.fixture_id == fixture_id)
            )

            if not match:
                raise ValueError(
                    "Demo match is not available in the database"
                )

            deliveries = db.scalars(
                select(Delivery).where(Delivery.match_id == match.id)
            ).all()

            deliveries = sorted(deliveries, key=_delivery_order)

            if not deliveries:
                raise ValueError(
                    "No recorded deliveries found for this demo match"
                )

            formatted_deliveries = []

            for item in deliveries:
                delivery = _format_delivery(item)

                delivery["batter_profile"] = visual_metadata["players"].get(
                    str(item.batter_id)
                )
                delivery["bowler_profile"] = visual_metadata["players"].get(
                    str(item.bowler_id)
                )

                formatted_deliveries.append(delivery)

            home_team = visual_metadata["teams"].get(
                str(match.home_team_id)
            ) if match.home_team_id is not None else None

            away_team = visual_metadata["teams"].get(
                str(match.away_team_id)
            ) if match.away_team_id is not None else None

            return {
                "fixture_id": fixture_id,
                "match": {
                    "home_team": match.home_team_name,
                    "away_team": match.away_team_name,
                    "home_team_data": home_team,
                    "away_team_data": away_team,
                    "venue": match.venue,
                    "league": match.league,
                    "status": "DEMO_REPLAY",
                },
                "deliveries": formatted_deliveries,
                # Retained internally so reset() can rebuild the same session
                # with the same verified player/team metadata.
                "fixture_data": fixture_data,
            }

    def start(
        self,
        session_id,
        fixture_id=DEMO_FIXTURE_ID,
        fixture_data=None,
    ):
        if not session_id or len(session_id) > 100:
            raise ValueError("A valid session_id is required")

        data = self._load_deliveries(
            fixture_id,
            fixture_data=fixture_data,
        )

        with _sessions_lock:
            _sessions[session_id] = {
                **data,
                "cursor": 0,
                "revealed": [],
                "runs": {1: 0, 2: 0},
                "wickets": {1: 0, 2: 0},
                "legal_balls": {1: 0, 2: 0},
            }

        return self.get_state(session_id)

    def _next_legal_delivery(self, state):
        for index in range(state["cursor"], len(state["deliveries"])):
            delivery = state["deliveries"][index]
            if delivery["is_legal"]:
                return delivery

        return None

    def get_state(self, session_id):
        with _sessions_lock:
            state = _sessions.get(session_id)

            if not state:
                raise ValueError(
                    "Demo session not found. Start the demo first."
                )

            upcoming = self._next_legal_delivery(state)

            return {
                "success": True,
                "mode": "DEMO_REPLAY",
                "fixture_id": state["fixture_id"],
                "match": state["match"],
                "total_deliveries": len(state["deliveries"]),
                "revealed_deliveries": state["cursor"],
                "remaining_deliveries": (
                    len(state["deliveries"]) - state["cursor"]
                ),
                "completed": (
                    state["cursor"] >= len(state["deliveries"])
                ),
                "scoreboard": [
                    {
                        "innings": innings,
                        "runs": state["runs"][innings],
                        "wickets": state["wickets"][innings],
                        "legal_balls": state["legal_balls"][innings],
                        "overs": (
                            f"{state['legal_balls'][innings] // 6}."
                            f"{state['legal_balls'][innings] % 6}"
                        ),
                    }
                    for innings in (1, 2)
                ],
                "current_delivery": (
                    state["revealed"][-1]
                    if state["revealed"]
                    else None
                ),
                "next_prediction_target": (
                    {
                        "delivery_id": upcoming["id"],
                        "innings": upcoming["innings"],
                        "over_ball": upcoming["over_ball"],
                        "batter": upcoming["batter"],
                        "bowler": upcoming["bowler"],
                        "batter_profile": upcoming.get("batter_profile"),
                        "bowler_profile": upcoming.get("bowler_profile"),
                    }
                    if upcoming
                    else None
                ),
            }

    def submit_prediction(self, session_id, user_id, choice):
        choice = str(choice).upper()

        if choice not in VALID_CHOICES:
            raise ValueError(
                f"Invalid choice. Choose one of: {', '.join(sorted(VALID_CHOICES))}"
            )

        with _sessions_lock:
            state = _sessions.get(session_id)

            if not state:
                raise ValueError("Demo session not found. Start the demo first.")

            target = self._next_legal_delivery(state)

            if not target:
                raise ValueError("The demo replay is complete.")

            with SessionLocal() as db:
                user = db.scalar(
                    select(User).where(User.id == user_id)
                )

                if not user or not user.is_active:
                    raise ValueError("Active user account not found.")

                existing = db.scalar(
                    select(DemoPrediction).where(
                        DemoPrediction.session_id == session_id,
                        DemoPrediction.provider_delivery_id == target["id"],
                        DemoPrediction.user_id == user_id,
                    )
                )

                if existing:
                    raise ValueError(
                        "You have already predicted this delivery."
                    )

                prediction = DemoPrediction(
                    session_id=session_id,
                    fixture_id=state["fixture_id"],
                    provider_delivery_id=target["id"],
                    innings_number=target["innings"],
                    over_ball=target["over_ball"],
                    user_id=user_id,
                    choice=choice,
                    status="PENDING",
                )

                db.add(prediction)
                db.commit()

                return {
                    "success": True,
                    "message": (
                        "Prediction submitted. Reveal the next ball to see the result."
                    ),
                    "prediction": {
                        "delivery_id": target["id"],
                        "innings": target["innings"],
                        "over_ball": target["over_ball"],
                        "choice": choice,
                        "status": "PENDING",
                    },
                }

    def _settle_predictions(self, session_id, fixture_id, delivery):
        actual_outcome = _classify_delivery(delivery)

        if actual_outcome is None:
            return []

        results = []

        with SessionLocal() as db:
            predictions = db.scalars(
                select(DemoPrediction).where(
                    DemoPrediction.session_id == session_id,
                    DemoPrediction.provider_delivery_id == delivery["id"],
                    DemoPrediction.status == "PENDING",
                )
            ).all()

            for prediction in predictions:
                is_correct = prediction.choice == actual_outcome
                points = DEMO_POINTS_PER_CORRECT if is_correct else 0

                prediction.actual_outcome = actual_outcome
                prediction.is_correct = is_correct
                prediction.points_awarded = points
                prediction.status = "SETTLED"

                if is_correct:
                    existing_ledger = db.scalar(
                        select(DemoScoreLedger).where(
                            DemoScoreLedger.user_id == prediction.user_id,
                            DemoScoreLedger.session_id == session_id,
                            DemoScoreLedger.provider_delivery_id == delivery["id"],
                            DemoScoreLedger.reason == "CORRECT_PREDICTION",
                        )
                    )

                    if not existing_ledger:
                        db.add(
                            DemoScoreLedger(
                                user_id=prediction.user_id,
                                session_id=session_id,
                                fixture_id=fixture_id,
                                provider_delivery_id=delivery["id"],
                                points_delta=points,
                                reason="CORRECT_PREDICTION",
                            )
                        )

                results.append({
                    "user_id": prediction.user_id,
                    "choice": prediction.choice,
                    "actual_outcome": actual_outcome,
                    "is_correct": is_correct,
                    "points_awarded": points,
                })

            db.commit()

        return results

    def next_delivery(self, session_id):
        with _sessions_lock:
            state = _sessions.get(session_id)

            if not state:
                raise ValueError("Demo session not found. Start the demo first.")

            if state["cursor"] >= len(state["deliveries"]):
                return {
                    **self.get_state(session_id),
                    "message": "The demo replay is complete.",
                }

            revealed_this_step = []
            settled_predictions = []

            # Reveal intervening illegal deliveries too, then stop
            # after the next legal delivery.
            while state["cursor"] < len(state["deliveries"]):
                delivery = state["deliveries"][state["cursor"]]
                innings = delivery["innings"]

                state["runs"][innings] += delivery["runs"]["total"]

                if delivery["is_wicket"]:
                    state["wickets"][innings] += 1

                if delivery["is_legal"]:
                    state["legal_balls"][innings] += 1

                state["cursor"] += 1
                state["revealed"].append(delivery)
                revealed_this_step.append(delivery)

                if delivery["is_legal"]:
                    settled_predictions = self._settle_predictions(
                        session_id,
                        state["fixture_id"],
                        delivery,
                    )
                    break

            return {
                "success": True,
                "mode": "DEMO_REPLAY",
                "revealed_deliveries": revealed_this_step,
                "settled_predictions": settled_predictions,
                "state": self.get_state(session_id),
            }

    def get_user_points(self, session_id, user_id):
        with _sessions_lock:
            if session_id not in _sessions:
                raise ValueError("Demo session not found.")

        with SessionLocal() as db:
            points = db.scalar(
                select(func.coalesce(func.sum(DemoScoreLedger.points_delta), 0)).where(
                    DemoScoreLedger.session_id == session_id,
                    DemoScoreLedger.user_id == user_id,
                )
            )

            return {
                "success": True,
                "session_id": session_id,
                "user_id": user_id,
                "demo_points": int(points or 0),
            }

    def reset(self, session_id):
        with _sessions_lock:
            state = _sessions.get(session_id)

            if not state:
                raise ValueError("Demo session not found.")

            fixture_id = state["fixture_id"]
            fixture_data = state.get("fixture_data")

        return self.start(
            session_id,
            fixture_id,
            fixture_data=fixture_data,
        )

    def get_ai_context(self, session_id):
        with _sessions_lock:
            state = _sessions.get(session_id)

            if not state:
                raise ValueError("Demo session not found. Start the demo first.")

            target = self._next_legal_delivery(state)

            if not target:
                raise ValueError("The demo replay is complete.")

            target_index = next(
                i
                for i in range(state["cursor"], len(state["deliveries"]))
                if state["deliveries"][i]["is_legal"]
            )

            previous = [
                d for d in state["deliveries"][:target_index]
                if d["innings"] == target["innings"]
            ]

            try:
                over_index = int(str(target["over_ball"]).split(".")[0])
                delivery_number = int(str(target["over_ball"]).split(".")[1])
            except (ValueError, IndexError):
                over_index, delivery_number = 0, 1

            current_over = [
                d for d in previous
                if int(str(d["over_ball"] or "0.0").split(".")[0]) == over_index
            ]

            runs = sum(d["runs"]["total"] for d in previous)
            wickets = sum(1 for d in previous if d["is_wicket"])
            legal_balls = sum(1 for d in previous if d["is_legal"])

            analytics = {
                "innings": target["innings"],
                "score_before_delivery": runs,
                "wickets_before_delivery": wickets,
                "legal_balls_before_delivery": legal_balls,
                "run_rate": (
                    round(runs / (legal_balls / 6), 2)
                    if legal_balls else 0
                ),
                "previous_deliveries": previous[-12:],
                "current_over_deliveries": current_over,
            }

            fixture = {
                "id": state["fixture_id"],
                "data_mode": "historical_demo",
                "status": "DEMO_REPLAY",
                "home_team": state["match"]["home_team"],
                "away_team": state["match"]["away_team"],
                "venue": state["match"]["venue"],
                "league": state["match"]["league"],
            }

            over_context = {
                "innings": target["innings"],
                "over_number": over_index + 1,
                "score": runs,
                "wickets": wickets,
                "legal_balls": legal_balls,
                "runs_in_over": sum(
                    d["runs"]["total"] for d in current_over
                ),
                "wickets_in_over": sum(
                    1 for d in current_over if d["is_wicket"]
                ),
                "recent_deliveries": current_over[-6:],
            }

            delivery_context = {
                "innings": target["innings"],
                "over_number": over_index + 1,
                "delivery_number": delivery_number,
                "batter": target["batter"],
                "bowler": target["bowler"],
                "score_before_delivery": runs,
                "wickets_before_delivery": wickets,
                "legal_balls_before_delivery": legal_balls,
                "recent_deliveries": previous[-6:],
            }

            return {
                "fixture": fixture,
                "analytics": analytics,
                "over_context": over_context,
                "delivery_context": delivery_context,
                "target_delivery_id": target["id"],
            }


demo_replay_service = DemoReplayService()
