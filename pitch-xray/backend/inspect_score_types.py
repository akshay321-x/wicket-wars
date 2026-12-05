
import json
from collections import defaultdict
from pprint import pprint

with open("fixture_response.json", "r", encoding="utf-8") as file:
    fixture = json.load(file)["data"]

scores = defaultdict(list)

for ball in fixture.get("balls", []):
    score = ball.get("score") or {}
    name = score.get("name", "UNKNOWN")

    scores[name].append({
        "ball_id": ball.get("id"),
        "inning": ball.get("scoreboard"),
        "ball": ball.get("ball"),
        "runs": score.get("runs"),
        "bye": score.get("bye"),
        "leg_bye": score.get("leg_bye"),
        "noball": score.get("noball"),
        "noball_runs": score.get("noball_runs"),
        "ball_is_legal": score.get("ball")
    })

for name, records in sorted(scores.items()):
    print(f"\n========== {name} ({len(records)} records) ==========")
    pprint(records[:5], width=120)

print("\n========== UNIQUE SCORE IDS ==========")
unique_scores = {}

for ball in fixture.get("balls", []):
    score = ball.get("score") or {}
    unique_scores[score.get("id")] = score

pprint(unique_scores, width=120)
