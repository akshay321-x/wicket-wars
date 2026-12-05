
import asyncio

from services.sportmonks_client import SportmonksClient
from services.normalization_service import NormalizationService
from services.analytics_service import AnalyticsService


FIXTURE_ID = 72065


async def main():
    client = SportmonksClient()
    normalizer = NormalizationService()

    # Fetch fixture details
    raw_fixture = await client.get_fixture_details(FIXTURE_ID)

    # Inspect API response
    print("\nRAW RESPONSE TYPE:", type(raw_fixture))

    if isinstance(raw_fixture, dict):
        print("RAW RESPONSE KEYS:", list(raw_fixture.keys()))

        raw_data = raw_fixture.get("data")
        print("RAW DATA TYPE:", type(raw_data))

        if isinstance(raw_data, dict):
            print("RAW DATA KEYS:", list(raw_data.keys()))
    else:
        print("RAW RESPONSE IS NOT A DICTIONARY")
        return

    # Normalize fixture
    normalized = normalizer.normalize_fixture(raw_fixture["data"])

    # Calculate analytics
    analytics = AnalyticsService.analyze_fixture(normalized)

    # Generate AI contexts
    over_context = AnalyticsService.build_over_context(
        normalized, analytics
    )

    delivery_context = AnalyticsService.build_delivery_context(
        normalized, analytics
    )

    print("\n========== OVER CONTEXT ==========")
    print(over_context)

    print("\n========== DELIVERY CONTEXT ==========")
    print(delivery_context)

    print("\n========== VERIFICATION ==========")
    print("Fixture ID:", analytics["fixture_id"])
    print("Innings analyzed:", len(analytics["innings"]))
    print("Total deliveries:", len(normalized.get("deliveries", [])))
    print("Over context generated:", bool(over_context))
    print("Delivery context generated:", bool(delivery_context))

    print("\nAI CONTEXT VERIFICATION COMPLETED")


if __name__ == "__main__":
    asyncio.run(main())
