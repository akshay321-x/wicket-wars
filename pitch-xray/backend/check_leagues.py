
import asyncio
import json
import logging

from services.sportmonks_client import SportmonksClient

logging.getLogger("httpx").setLevel(logging.WARNING)


async def main():
    client = SportmonksClient()

    print("\nFetching accessible leagues and their seasons...")

    result = await client._get(
        "leagues",
        {"include": "seasons"}
    )

    leagues = result.get("data", [])

    print(f"\nTotal leagues: {len(leagues)}")

    for league in leagues:
        print("\n" + "=" * 55)
        print("LEAGUE:", league.get("name"))
        print("LEAGUE ID:", league.get("id"))

        seasons = league.get("seasons", [])

        print("SEASONS RETURNED:", len(seasons))

        if seasons:
            print("\nFIRST SEASON RAW RESPONSE:")
            print(json.dumps(seasons[0], indent=2, default=str))

        print("\nALL SEASONS:")
        for season in seasons:
            print({
                "id": season.get("id"),
                "name": season.get("name"),
                "year": season.get("year"),
                "is_current": season.get("is_current"),
                "starting_at": season.get("starting_at"),
                "ending_at": season.get("ending_at"),
            })

    print("\nSeason catalogue inspection complete.")


if __name__ == "__main__":
    asyncio.run(main())
