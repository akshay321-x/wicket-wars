
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio

from services.sportmonks_client import SportmonksClient
from services.normalization_service import NormalizationService
from services.analytics_service import AnalyticsService


async def main():
    client = SportmonksClient()

    try:
        # ---------------------------------------
        # FETCH AND NORMALIZE FIXTURE
        # ---------------------------------------

        raw = await client.get_fixture_details(72065)

        if isinstance(raw, dict) and "data" in raw:
            raw = raw["data"]

        normalized = NormalizationService().normalize_fixture(raw)

        # ---------------------------------------
        # RAW OVER NUMBER CHECK
        # ---------------------------------------

        print("\nRAW OVER NUMBER CHECK:")

        for inning in normalized.get("innings", []):
            inning_number = inning["inning"]

            deliveries = [
                d for d in normalized["deliveries"]
                if str(d["innings"]) == str(inning_number)
            ]

            over_numbers = sorted(set(
                AnalyticsService._over_index(d["over_ball"])
                for d in deliveries
            ))

            print(f"\nINNINGS {inning_number}")
            print("Distinct raw over numbers:", over_numbers)

            for over in over_numbers:
                balls = [
                    d for d in deliveries
                    if AnalyticsService._over_index(
                        d["over_ball"]
                    ) == over
                ]

                legal = sum(
                    1 for d in balls
                    if AnalyticsService._is_legal(d)
                )

                print(
                    f"Over {over}: "
                    f"{legal} legal, "
                    f"{len(balls)} deliveries"
                )

        # ---------------------------------------
        # SAMPLE BALL NUMBERS
        # ---------------------------------------

        print("\nSAMPLE BALL NUMBERS:")

        for delivery in normalized["deliveries"][:15]:
            print(
                "Innings:", delivery["innings"],
                "| Ball:", delivery["over_ball"],
                "| Legal:", delivery["is_legal"]
            )

        print("\nLAST 10 BALL NUMBERS:")

        for delivery in normalized["deliveries"][-10:]:
            print(
                "Innings:", delivery["innings"],
                "| Ball:", delivery["over_ball"],
                "| Legal:", delivery["is_legal"]
            )

        # ---------------------------------------
        # ANALYTICS VERIFICATION
        # ---------------------------------------

        analytics = AnalyticsService.analyze_fixture(normalized)

        print("\nFIXTURE:", analytics["fixture_id"])

        print(
            "TOTAL DELIVERIES:",
            len(normalized.get("deliveries", []))
        )

        for inning in analytics["innings"]:
            print("\nINNINGS:", inning["inning"])
            print("Runs:", inning["runs"])
            print("Wickets:", inning["wickets"])
            print("Legal balls:", inning["legal_balls"])
            print("Run rate:", inning["run_rate"])
            print("Overs analyzed:", len(inning["over_summaries"]))

        print("\nAnalytics verification completed.")

    except Exception as error:
        print(f"\nAnalytics verification failed: {error}")


if __name__ == "__main__":
    asyncio.run(main())
