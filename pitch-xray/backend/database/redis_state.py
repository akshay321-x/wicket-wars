
import json
from datetime import datetime, timezone

from database.redis import redis_client

MATCH_STATE_TTL = 60 * 60 * 6


def _state_key(fixture_id):
    return f"pitchxray:match:{fixture_id}:state"


def _channel(fixture_id):
    return f"pitchxray:match:{fixture_id}:updates"


def save_match_state(snapshot: dict) -> dict:
    fixture = snapshot["fixture"]
    fixture_id = fixture["id"]

    deliveries = snapshot.get("deliveries", [])
    innings = snapshot.get("innings", [])

    latest_delivery = deliveries[-1] if deliveries else None

    teams = fixture.get("teams", {})
    local = teams.get("local", {})
    visitor = teams.get("visitor", {})

    scoreboard = []

    for item in innings:
        legal_balls = item.get("legal_balls", 0)

        scoreboard.append({
            "innings": item.get("inning"),
            "team_id": item.get("team_id"),
            "runs": item.get("official_runs", item.get("total_runs", 0)),
            "wickets": item.get("official_wickets", item.get("wickets", 0)),
            "overs": item.get("overs"),
            "legal_balls": legal_balls,
            "fours": item.get("fours", 0),
            "sixes": item.get("sixes", 0),
            "extras": item.get("extras", {}),
        })

    recent_deliveries = []

    for delivery in deliveries[-12:]:
        recent_deliveries.append({
            "id": delivery.get("id"),
            "innings": delivery.get("innings"),
            "over_ball": delivery.get("over_ball"),
            "batter": delivery.get("batter"),
            "bowler": delivery.get("bowler"),
            "runs": delivery.get("runs", {}),
            "extras": delivery.get("extras", {}),
            "is_wicket": delivery.get("is_wicket", False),
            "is_four": delivery.get("is_four", False),
            "is_six": delivery.get("is_six", False),
            "is_legal": delivery.get("is_legal", False),
            "dismissal_type": delivery.get("dismissal_type"),
        })

    state = {
        "fixture_id": fixture_id,
        "status": fixture.get("status"),
        "data_mode": fixture.get("data_mode"),
        "starting_at": fixture.get("starting_at"),

        "teams": {
            "local": local,
            "visitor": visitor,
        },

        "venue": fixture.get("venue"),
        "league": fixture.get("league"),
        "league_logo": fixture.get("league_logo"),
        "season": fixture.get("season"),

        "latest_delivery_id": (
            str(latest_delivery["id"]) if latest_delivery else None
        ),
        "current_innings": (
            latest_delivery.get("innings") if latest_delivery else None
        ),
        "innings_count": len(innings),
        "delivery_count": len(deliveries),

        "legal_balls": {
            str(item.get("inning")): item.get("legal_balls", 0)
            for item in innings
        },

        "scoreboard": scoreboard,
        "recent_deliveries": recent_deliveries,

        "validation": snapshot.get("validation", {}),

        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    redis_client.set(
        _state_key(fixture_id),
        json.dumps(state),
        ex=MATCH_STATE_TTL,
    )

    return state


def get_match_state(fixture_id: int):
    value = redis_client.get(_state_key(fixture_id))

    if value is None:
        return None

    return json.loads(value)


def publish_match_update(fixture_id: int, payload: dict):
    return redis_client.publish(
        _channel(fixture_id),
        json.dumps(payload),
    )


def delete_match_state(fixture_id: int):
    return redis_client.delete(_state_key(fixture_id))


def check_redis_state():
    return redis_client.ping()
