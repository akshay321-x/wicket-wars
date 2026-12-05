
import asyncio
from datetime import datetime, timedelta, timezone

from services.sportmonks_client import SportmonksClient


async def main():

    client = SportmonksClient()

    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=30)

    print("Searching Sportmonks fixtures...")
    print(f"From: {start_date}")
    print(f"To:   {end_date}")

    result = await client.get_fixtures_between(
        start_date.isoformat(),
        end_date.isoformat()
    )

    fixtures = result.get("data", [])

    print(f"\nFixtures found: {len(fixtures)}")

    if not fixtures:
        print("No fixtures found in this date range.")
        return

    for fixture in fixtures:

        local_team = fixture.get("localteam", {})
        visitor_team = fixture.get("visitorteam", {})

        print("\n--------------------------------")

        print("Fixture ID:", fixture.get("id"))

        print(
            "Match:",
            local_team.get("name", "Unknown"),
            "vs",
            visitor_team.get("name", "Unknown")
        )

        print("Date:", fixture.get("starting_at"))
        print("Status:", fixture.get("status"))
        print("Live:", fixture.get("live"))
        print("League ID:", fixture.get("league_id"))


if __name__ == "__main__":
    asyncio.run(main())
