
import asyncio

from services.live_data_service import LiveDataService
from services.normalization_service import NormalizationService
from database.redis_state import (
    save_match_state,
    get_match_state,
)


async def main():
    print("Fetching fixture 72065...")

    service = LiveDataService()
    fixture = await service.get_fixture(72065)

    if not fixture:
        raise RuntimeError("Fixture not found")

    snapshot = NormalizationService().normalize_fixture(fixture)

    print("Saving match state to Redis...")
    saved = save_match_state(snapshot)

    print("Reading match state from Redis...")
    loaded = get_match_state(72065)

    assert loaded is not None
    assert loaded["fixture_id"] == 72065
    assert loaded["delivery_count"] == 246

    print("\nREDIS STATE TEST PASSED")
    print("Fixture:", loaded["fixture_id"])
    print("Status:", loaded["status"])
    print("Latest delivery:", loaded["latest_delivery_id"])
    print("Deliveries:", loaded["delivery_count"])
    print("Legal balls:", loaded["legal_balls"])


if __name__ == "__main__":
    asyncio.run(main())
