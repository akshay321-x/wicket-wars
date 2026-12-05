
import asyncio
import json
import logging

from services.sportmonks_client import SportmonksClient

logging.getLogger("httpx").setLevel(logging.WARNING)


async def main():
    client = SportmonksClient()

    season_id = 1836

    print(f"\nInspecting fixtures for season {season_id}...")

    result = await client._get(
        "fixtures",
        {
            "filter[season_id]": season_id,
            "include": "localteam,visitorteam,league,season"
        }
    )

    fixtures = result.get("data", [])

    if fixtures:
        print("\nFIRST FIXTURE RAW RESPONSE:")
        print(json.dumps(fixtures[0], indent=2, default=str))
    else:
        print("\nNo fixtures found for this season.")

    meta = result.get("meta", {})

    print("\nREQUEST SUCCESSFUL")
    print("Fixtures returned:", len(fixtures))

    print("\nPAGINATION / METADATA:")
    print(json.dumps(meta, indent=2, default=str))

    print("\nFIXTURE SUMMARY:")

    for fixture in fixtures:
        print({
            "id": fixture.get("id"),
            "name": fixture.get("name"),
            "status": fixture.get("status"),
            "starting_at": fixture.get("starting_at"),
            "league_id": fixture.get("league_id"),
            "season_id": fixture.get("season_id"),
        })


if __name__ == "__main__":
    asyncio.run(main())
