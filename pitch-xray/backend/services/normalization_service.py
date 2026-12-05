
from typing import Any


class NormalizationError(Exception):
    """Raised when Sportmonks fixture data cannot be normalized."""


class NormalizationService:

    @staticmethod
    def _safe_int(value: Any, default: int = 0) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _player_summary(player: dict | None) -> dict | None:
        if not isinstance(player, dict):
            return None

        return {
            "id": player.get("id"),
            "name": player.get("fullname"),
            "batting_style": player.get("battingstyle"),
            "bowling_style": player.get("bowlingstyle"),
            "image": player.get("image_path"),
        }

    def normalize_fixture(self, fixture: dict) -> dict:
        if not isinstance(fixture, dict):
            raise NormalizationError("Fixture must be a dictionary.")

        raw_balls = fixture.get("balls", [])
        raw_innings = fixture.get("runs", [])

        if not isinstance(raw_balls, list):
            raise NormalizationError("Fixture balls must be a list.")

        if not isinstance(raw_innings, list):
            raise NormalizationError("Fixture runs must be a list.")

        innings_lookup = {
            f"S{item.get('inning')}": item
            for item in raw_innings
            if item.get("inning") is not None
        }

        innings_data = {}

        for scoreboard, official in innings_lookup.items():
            innings_data[scoreboard] = {
                "inning": official.get("inning"),
                "team_id": official.get("team_id"),
                "official_runs": self._safe_int(official.get("score")),
                "official_wickets": self._safe_int(
                    official.get("wickets")
                ),
                "overs": official.get("overs"),
                "deliveries": [],
                "total_runs": 0,
                "wickets": 0,
                "legal_balls": 0,
                "fours": 0,
                "sixes": 0,
                "extras": {
                    "byes": 0,
                    "leg_byes": 0,
                    "no_balls": 0,
                    "no_ball_runs": 0,
                },
            }

        normalized_deliveries = []
        seen_ids = set()

        for ball in raw_balls:
            scoreboard = ball.get("scoreboard")

            if scoreboard not in innings_data:
                raise NormalizationError(
                    f"Unknown innings scoreboard: {scoreboard}"
                )

            delivery_id = ball.get("id")

            if delivery_id is None:
                raise NormalizationError(
                    "Delivery is missing its unique ID."
                )

            if delivery_id in seen_ids:
                raise NormalizationError(
                    f"Duplicate delivery ID: {delivery_id}"
                )

            seen_ids.add(delivery_id)

            score = ball.get("score") or {}

            raw_runs = self._safe_int(score.get("runs"))
            byes = self._safe_int(score.get("bye"))
            leg_byes = self._safe_int(score.get("leg_bye"))
            no_balls = self._safe_int(score.get("noball"))
            no_ball_runs = self._safe_int(score.get("noball_runs"))

            is_legal = bool(score.get("ball"))
            is_wicket = bool(score.get("is_wicket"))
            is_four = bool(score.get("four"))
            is_six = bool(score.get("six"))

            # Verified against fixture 72065.
            # Keep raw fields so this calculation can be
            # revalidated against other competitions/formats.
            total_delivery_runs = raw_runs + byes + leg_byes

            batter = self._player_summary(ball.get("batsman"))
            bowler = self._player_summary(ball.get("bowler"))

            delivery = {
                "id": delivery_id,
                "fixture_id": ball.get("fixture_id"),
                "innings": innings_data[scoreboard]["inning"],
                "scoreboard": scoreboard,
                "team_id": ball.get("team_id"),
                "over_ball": ball.get("ball"),
                "batter": batter,
                "bowler": bowler,
                "batter_id": ball.get("batsman_id"),
                "bowler_id": ball.get("bowler_id"),
                "dismissed_batter_id": ball.get("batsmanout_id"),
                "runs": {
                    "raw": raw_runs,
                    "byes": byes,
                    "leg_byes": leg_byes,
                    "total": total_delivery_runs,
                },
                "extras": {
                    "byes": byes,
                    "leg_byes": leg_byes,
                    "no_balls": no_balls,
                    "no_ball_runs": no_ball_runs,
                    "score_name": score.get("name"),
                },
                "is_legal": is_legal,
                "is_wicket": is_wicket,
                "is_four": is_four,
                "is_six": is_six,
                "dismissal_type": (
                    score.get("name") if is_wicket else None
                ),
            }

            normalized_deliveries.append(delivery)

            innings = innings_data[scoreboard]
            innings["deliveries"].append(delivery)
            innings["total_runs"] += total_delivery_runs
            innings["wickets"] += int(is_wicket)
            innings["legal_balls"] += int(is_legal)
            innings["fours"] += int(is_four)
            innings["sixes"] += int(is_six)

            innings["extras"]["byes"] += byes
            innings["extras"]["leg_byes"] += leg_byes
            innings["extras"]["no_balls"] += no_balls
            innings["extras"]["no_ball_runs"] += no_ball_runs

        validation = []

        for scoreboard, innings in innings_data.items():
            runs_match = (
                innings["total_runs"] == innings["official_runs"]
            )
            wickets_match = (
                innings["wickets"] == innings["official_wickets"]
            )

            validation.append({
                "innings": innings["inning"],
                "calculated_runs": innings["total_runs"],
                "official_runs": innings["official_runs"],
                "runs_match": runs_match,
                "calculated_wickets": innings["wickets"],
                "official_wickets": innings["official_wickets"],
                "wickets_match": wickets_match,
                "legal_balls": innings["legal_balls"],
            })

        localteam = fixture.get("localteam") or {}
        visitorteam = fixture.get("visitorteam") or {}
        venue = fixture.get("venue") or {}

        return {
            "fixture": {
                "id": fixture.get("id"),
                "status": fixture.get("status"),
                "starting_at": fixture.get("starting_at"),
                "data_mode": (
                    "historical"
                    if str(fixture.get("status", "")).lower()
                    == "finished"
                    else "check_status"
                ),
               "teams": {
    "local": {
        "id": localteam.get("id"),
        "name": localteam.get("name"),
        "code": localteam.get("code"),
        "logo": localteam.get("image_path"),
    },
    "visitor": {
        "id": visitorteam.get("id"),
        "name": visitorteam.get("name"),
        "code": visitorteam.get("code"),
        "logo": visitorteam.get("image_path"),
    },
},
"venue": venue.get("name"),
"league": (fixture.get("league") or {}).get("name"),
"league_logo": (fixture.get("league") or {}).get("image_path"),
"season": (fixture.get("season") or {}).get("name"),
            },
            "innings": list(innings_data.values()),
            "deliveries": normalized_deliveries,
            "validation": {
                "all_runs_match": all(
                    item["runs_match"] for item in validation
                ),
                "all_wickets_match": all(
                    item["wickets_match"] for item in validation
                ),
                "innings": validation,
            },
        }
