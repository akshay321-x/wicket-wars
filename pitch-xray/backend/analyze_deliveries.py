
import json
from pathlib import Path
from collections import Counter, defaultdict


with open(
    Path("fixture_response.json"),
    encoding="utf-8"
) as file:

    fixture = json.load(file)["data"]


balls = fixture.get("balls", [])

innings = defaultdict(list)

for delivery in balls:
    innings[delivery.get("scoreboard")].append(delivery)


# ----------------------------------
# 1. SCORE DISTRIBUTION
# ----------------------------------

print("\n========== SCORE DISTRIBUTION ==========")

score_names = Counter(
    delivery.get("score", {}).get("name", "UNKNOWN")
    for delivery in balls
)

for name, count in score_names.most_common():
    print(f"{name}: {count}")


# ----------------------------------
# 2. DELIVERY DETAILS
# ----------------------------------

print("\n========== DELIVERY COUNTS ==========")

for innings_id, deliveries in innings.items():

    print(f"\nInnings: {innings_id}")
    print("Total records:", len(deliveries))

    total_runs = sum(
        (d.get("score") or {}).get("runs", 0) or 0
        for d in deliveries
    )

    legal_balls = sum(
        1
        for d in deliveries
        if (d.get("score") or {}).get("ball") is True
    )

    wickets = sum(
        1
        for d in deliveries
        if (d.get("score") or {}).get("is_wicket") is True
    )

    print("Runs from delivery records:", total_runs)
    print("Legal-ball indicators:", legal_balls)
    print("Wicket indicators:", wickets)


# ----------------------------------
# 3. DUPLICATE DELIVERY LABELS
# ----------------------------------

print("\n========== DUPLICATE LABELS ==========")

for innings_id, deliveries in innings.items():

    labels = Counter(
        str(d.get("ball"))
        for d in deliveries
    )

    duplicates = {
        label: count
        for label, count in labels.items()
        if count > 1
    }

    print(f"\n{innings_id}:", duplicates)

    for label in duplicates:

        matching = [
            d for d in deliveries
            if str(d.get("ball")) == label
        ]

        for d in matching:

            score = d.get("score") or {}

            print({
                "ball": d.get("ball"),
                "score_name": score.get("name"),
                "runs": score.get("runs"),
                "is_legal_ball": score.get("ball"),
                "is_wicket": score.get("is_wicket"),
                "batsman": d.get("batsman", {}).get("fullname"),
                "bowler": d.get("bowler", {}).get("fullname")
            })


# ----------------------------------
# 4. WICKET EVENTS
# ----------------------------------

print("\n========== WICKET EVENTS ==========")

for d in balls:

    score = d.get("score") or {}

    if score.get("is_wicket"):

        print({
            "innings": d.get("scoreboard"),
            "ball": d.get("ball"),
            "batter": d.get("batsman", {}).get("fullname"),
            "bowler": d.get("bowler", {}).get("fullname"),
            "outcome": score.get("name"),
            "dismissed_player_id": d.get("batsmanout_id")
        })


# ----------------------------------
# 5. FIRST AND LAST DELIVERIES
# ----------------------------------

print("\n========== DELIVERY ORDER ==========")

for innings_id, deliveries in innings.items():

    print(f"\n{innings_id}")

    print("First 5 records:")

    for d in deliveries[:5]:
        print(d.get("ball"), d.get("score", {}).get("name"))

    print("Last 5 records:")

    for d in deliveries[-5:]:
        print(d.get("ball"), d.get("score", {}).get("name"))


# ----------------------------------
# 6. SCORECARD COMPARISON
# ----------------------------------

print("\n========== SCORECARD COMPARISON ==========")

for run in fixture.get("runs", []):

    print({
        "innings": run.get("inning"),
        "scoreboard": "S" + str(run.get("inning")),
        "runs": run.get("score"),
        "wickets": run.get("wickets"),
        "overs": run.get("overs")
    })
