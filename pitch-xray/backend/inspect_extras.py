
import json
from collections import defaultdict

with open("fixture_response.json", "r", encoding="utf-8") as file:
    fixture = json.load(file)["data"]

extra_fields = ["wide", "noball", "bye", "leg_bye", "penalty"]

extras = defaultdict(lambda: {
    "records": 0,
    "total_runs": 0,
    **{field: 0 for field in extra_fields}
})

for ball in fixture.get("balls", []):
    inning = ball.get("scoreboard")
    score = ball.get("score") or {}

    extras[inning]["records"] += 1
    extras[inning]["total_runs"] += score.get("runs") or 0

    for field in extra_fields:
        extras[inning][field] += score.get(field, 0) or 0

print("\n========== EXTRAS SUMMARY ==========")

for inning, values in extras.items():
    print(f"\n{inning}")
    for key, value in values.items():
        print(f"{key}: {value}")

print("\n========== DELIVERY SCORE OBJECTS ==========")

for ball in fixture.get("balls", []):
    score = ball.get("score") or {}

    if any((score.get(field) or 0) > 0 for field in extra_fields):
        print({
            "ball_id": ball.get("id"),
            "inning": ball.get("scoreboard"),
            "ball": ball.get("ball"),
            "score": score
        })
