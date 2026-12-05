
import asyncio
import json

from services.normalization_service import NormalizationService
from services.analytics_service import AnalyticsService
from services.ai_service import AIService


async def main():
    with open(
        "fixture_response.json",
        "r",
        encoding="utf-8"
    ) as file:
        response = json.load(file)

    fixture_data = response.get("data", response)

    normalized = NormalizationService().normalize_fixture(
        fixture_data
    )

    analytics = AnalyticsService().analyze_fixture(normalized)

    ai_service = AIService()

    insights = await ai_service.generate_insights(
        fixture=normalized["fixture"],
        analytics=analytics,
    )

    print("\nAI HEADLINE:")
    print(insights["headline"])

    print("\nAI SUMMARY:")
    print(insights["summary"])

    print("\nTACTICAL INSIGHTS:")

    for index, insight in enumerate(
        insights["insights"],
        start=1
    ):
        print(f"\n{index}. {insight['title']}")
        print("Observation:", insight["observation"])
        print("Interpretation:", insight["interpretation"])
        print("Evidence:", insight["evidence"])
        print("Confidence:", insight["confidence"])

    print("\nDATA LIMITATIONS:")
    print(insights["data_limitations"])


if __name__ == "__main__":
    asyncio.run(main())
