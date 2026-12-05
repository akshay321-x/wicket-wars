
import json
from pathlib import Path
from collections import Counter


with open(
    Path("fixture_response.json"),
    encoding="utf-8"
) as file:

    response = json.load(file)


fixture = response["data"]
balls = fixture.get("balls", [])


def show(title, obj):

    print(f"\n{'=' * 55}")
    print(title)
    print("=" * 55)

    print(
        json.dumps(
            obj,
            indent=4,
            ensure_ascii=False
        )
    )


print("TOTAL BALL RECORDS:", len(balls))

if not balls:
    raise SystemExit("No ball records available")


# Inspect nested relationships
first_ball = balls[0]

show("FIRST BALL - COMPLETE RECORD", first_ball)

show("NESTED SCORE", first_ball.get("score"))

show("NESTED BATSMAN", first_ball.get("batsman"))

show("NESTED BOWLER", first_ball.get("bowler"))

# Inspect all delivery scoreboard identifiers
print("\nSCOREBOARD DISTRIBUTION:")

print(
    Counter(
        ball.get("scoreboard")
        for ball in balls
    )
)

# Inspect delivery ordering
print("\nFIRST 15 DELIVERIES:")

for ball in balls[:15]:

    print({
        "ball": ball.get("ball"),
        "scoreboard": ball.get("scoreboard"),
        "batsman_id": ball.get("batsman_id"),
        "bowler_id": ball.get("bowler_id"),
        "score_id": ball.get("score_id")
    })

# Check missing values
print("\nMISSING FIELD COUNTS:")

for field in [
    "ball",
    "scoreboard",
    "batsman_id",
    "bowler_id",
    "score"
]:

    missing = sum(
        1 for ball in balls
        if ball.get(field) is None
    )

    print(f"{field}: {missing}")
