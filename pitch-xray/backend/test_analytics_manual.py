
import json

from services.normalization_service import NormalizationService
from services.analytics_service import AnalyticsService


with open("fixture_response.json", "r", encoding="utf-8") as file:
    response = json.load(file)

fixture = response.get("data", response)

normalized = NormalizationService().normalize_fixture(fixture)
analytics = AnalyticsService().analyze_fixture(normalized)

print("\nFIXTURE ID:", analytics["fixture_id"])
print("DATA MODE:", analytics["data_mode"])

for innings in analytics["innings"]:
    print("\n------------------------------")
    print("INNINGS:", innings["innings"])
    print("SCORE:", innings["score"], "/", innings["wickets"])
    print("OVERS:", innings["overs_display"])
    print("RUN RATE:", innings["run_rate"])
    print("DOT BALLS:", innings["dot_balls"])
    print("DOT BALL %:", innings["dot_ball_percentage"])
    print("BOUNDARIES:", innings["boundaries"])
    print("PHASES:", innings["phases"])
    print("RECENT OVERS:", innings["recent_overs"])

    print(
        "BATTER RECORDS:",
        len(innings["player_involvement"]["batters"])
    )
    print(
        "BOWLER RECORDS:",
        len(innings["player_involvement"]["bowlers"])
    )

    if "chase" in innings:
        print("CHASE:", innings["chase"])
