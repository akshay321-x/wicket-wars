
import asyncio
import json

from services.sportmonks_client import SportmonksClient


async def main():

    client = SportmonksClient()

    fixture_id = int(input("Enter fixture ID: "))

    print("\nFetching fixture details...")

    result = await client.get_fixture_details(
        fixture_id
    )

    fixture = result.get("data")

    if not fixture:
        print("Fixture not found.")
        return

    print("\nFixture retrieved successfully!")

    print("Fixture ID:", fixture.get("id"))
    print("Status:", fixture.get("status"))
    print("Starting at:", fixture.get("starting_at"))

    print("\nAvailable response fields:")

    for key, value in fixture.items():

        if isinstance(value, list):
            print(f"{key}: list ({len(value)} items)")

        elif isinstance(value, dict):
            print(f"{key}: object")

        else:
            print(f"{key}: {value}")

    with open(
        "fixture_response.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nFull response saved to fixture_response.json")


if __name__ == "__main__":
    asyncio.run(main())
