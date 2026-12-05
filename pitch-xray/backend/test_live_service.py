import asyncio

from services.live_data_service import LiveDataService


async def main():
    service = LiveDataService()

    fixture = await service.get_fixture(72065)

    print("Fixture fetched successfully")
    print("Fixture ID:", fixture.get("id"))
    print("Status:", fixture.get("status"))
    print("Starting time:", fixture.get("starting_at"))

    balls = fixture.get("balls", [])
    print("Ball records:", len(balls))


if __name__ == "__main__":
    asyncio.run(main())