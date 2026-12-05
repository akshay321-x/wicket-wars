
import json

with open("fixture_response.json", "r", encoding="utf-8") as file:
    response = json.load(file)

fixture = response.get("data", response)

print("\nINNINGS SCORECARD:")
for innings in fixture.get("runs", []):
    print(json.dumps(innings, indent=2))

print("\nSPECIAL DELIVERIES:")
count = 0

for ball in fixture.get("balls", []):
    score = ball.get("score", {})

    if (
        score.get("is_wicket")
        or score.get("bye")
        or score.get("leg_bye")
        or not score.get("ball")
    ):
        print(json.dumps({
            "id": ball.get("id"),
            "over_ball": ball.get("ball"),
            "scoreboard": ball.get("scoreboard"),
            "score": score,
            "batsmanout_id": ball.get("batsmanout_id"),
            "bowler_id": ball.get("bowler_id")
        }, indent=2))

        count += 1
        if count >= 10:
            break
