import asyncio
import json

from services.sportmonks_client import SportmonksClient


async def main():

    client = SportmonksClient()

    print("\nConnecting to Sportmonks...")

    result = await client.get_live_scores()

    fixtures = result.get("data", [])

    print("\nConnection successful!")

    print("Total live fixtures:", len(fixtures))

    print("Response keys:", list(result.keys()))

    if not fixtures:

        print(
            "\nNo live fixtures currently available."
        )

        return

    first_fixture = fixtures[0]

    print("\nFirst fixture information:")

    print(
        json.dumps(
            first_fixture,
            indent=2,
            default=str
        )
    )


if __name__ == "__main__":

    asyncio.run(main())