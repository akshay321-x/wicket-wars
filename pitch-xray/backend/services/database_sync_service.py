
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert

from database.mysql import SessionLocal
from database.models import Match, Innings, Delivery


def to_int(value, default=0):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return default


def to_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).replace(tzinfo=None)
    except ValueError:
        return None


def sync_fixture_snapshot(snapshot: dict) -> dict:
    fixture = snapshot["fixture"]
    innings_data = snapshot["innings"]
    deliveries_data = snapshot["deliveries"]

    fixture_id = fixture.get("id")
    if fixture_id is None:
        raise ValueError("Missing fixture ID")

    teams = fixture.get("teams") or {}
    local = teams.get("local") or {}
    visitor = teams.get("visitor") or {}

    inserted = 0
    updated = 0

    with SessionLocal() as db:
        try:
            # Match
            match = db.scalar(
                select(Match).where(Match.fixture_id == fixture_id)
            )

            if match is None:
                match = Match(fixture_id=fixture_id)
                db.add(match)

            match.status = str(fixture.get("status") or "unknown")
            match.data_mode = str(
                fixture.get("data_mode") or "check_status"
            )
            match.home_team_id = local.get("id")
            match.away_team_id = visitor.get("id")
            match.home_team_name = local.get("name")
            match.away_team_name = visitor.get("name")
            match.venue = fixture.get("venue")
            match.league = fixture.get("league")
            match.starting_at = to_datetime(fixture.get("starting_at"))

            db.flush()
            match_id = match.id

            # Innings
            innings_ids = {}

            for item in innings_data:
                number = to_int(item.get("inning"))
                if number <= 0:
                    continue

                innings = db.scalar(
                    select(Innings).where(
                        Innings.match_id == match_id,
                        Innings.innings_number == number,
                    )
                )

                if innings is None:
                    innings = Innings(
                        match_id=match_id,
                        innings_number=number,
                    )
                    db.add(innings)

                innings.team_id = item.get("team_id")
                innings.runs = to_int(item.get("total_runs"))
                innings.wickets = to_int(item.get("wickets"))
                innings.legal_balls = to_int(item.get("legal_balls"))

                db.flush()
                innings_ids[number] = innings.id

            # Deliveries
            for item in deliveries_data:
                provider_id = item.get("id")
                if provider_id is None:
                    raise ValueError("Delivery missing unique provider ID")

                number = to_int(item.get("innings"))
                runs = item.get("runs") or {}
                batter = item.get("batter") or {}
                bowler = item.get("bowler") or {}

                values = {
                    "match_id": match_id,
                    "innings_id": innings_ids.get(number),
                    "provider_delivery_id": str(provider_id),
                    "innings_number": number,
                    "scoreboard": item.get("scoreboard"),
                    "over_ball": str(item.get("over_ball"))
                        if item.get("over_ball") is not None else None,
                    "batter_id": item.get("batter_id"),
                    "bowler_id": item.get("bowler_id"),
                    "batter_name": batter.get("name"),
                    "bowler_name": bowler.get("name"),
                    "runs_raw": to_int(runs.get("raw")),
                    "byes": to_int(runs.get("byes")),
                    "leg_byes": to_int(runs.get("leg_byes")),
                    "total_runs": to_int(runs.get("total")),
                    "is_legal": bool(item.get("is_legal")),
                    "is_wicket": bool(item.get("is_wicket")),
                    "is_four": bool(item.get("is_four")),
                    "is_six": bool(item.get("is_six")),
                    "dismissal_type": item.get("dismissal_type"),
                    "raw_data": item,
                }

                existing_id = db.scalar(
                    select(Delivery.id).where(
                        Delivery.match_id == match_id,
                        Delivery.provider_delivery_id == str(provider_id),
                    )
                )

                statement = mysql_insert(Delivery).values(**values)
                statement = statement.on_duplicate_key_update(
                    **{
                        key: statement.inserted[key]
                        for key in values
                        if key not in (
                            "match_id",
                            "provider_delivery_id",
                        )
                    }
                )

                db.execute(statement)

                if existing_id is None:
                    inserted += 1
                else:
                    updated += 1

            db.commit()

            return {
                "fixture_id": fixture_id,
                "match_db_id": match_id,
                "innings_saved": len(innings_ids),
                "deliveries_inserted": inserted,
                "deliveries_updated": updated,
                "total_deliveries": len(deliveries_data),
                "status": "success",
            }

        except Exception:
            db.rollback()
            raise
