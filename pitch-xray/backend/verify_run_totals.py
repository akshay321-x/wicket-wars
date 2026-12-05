
import json
from collections import defaultdict

with open("fixture_response.json", "r", encoding="utf-8") as file:
    fixture = json.load(file)["data"]

totals = defaultdict(lambda: {
    "raw_runs": 0,
    "bye_runs": 0,
    "leg_bye_runs": 0,
    "calculated_runs": 0,
    "legal_balls": 0,
    "deliveries": 0
})

for ball in fixture.get("balls", []):
    inning = ball.get("scoreboard")
    score = ball.get("score") or {}

    runs = score.get("runs") or 0
    bye = score.get("bye") or 0
    leg_bye = score.get("leg_bye") or 0

    totals[inning]["deliveries"] += 1
    totals[inning]["raw_runs"] += runs
    totals[inning]["bye_runs"] += bye
    totals[inning]["leg_bye_runs"] += leg_bye

    totals[inning]["calculated_runs"] += runs + bye + leg_bye

    if score.get("ball") is True:
        totals[inning]["legal_balls"] += 1

official_scores = {
    f"S{run['inning']}": run["score"]
    for run in fixture.get("runs", [])
}

for inning, values in totals.items():
    print(f"\n========== {inning} ==========")

    for key, value in values.items():
        print(f"{key}: {value}")

    official = official_scores.get(inning)
    print("Official score:", official)
    print("Difference:", official - values["calculated_runs"])
