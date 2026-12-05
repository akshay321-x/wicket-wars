
import asyncio

from services.live_data_service import LiveDataService
from services.normalization_service import NormalizationService
from services.database_sync_service import sync_fixture_snapshot


async def main():
    print("Fetching fixture 72065...")

    service = LiveDataService()
    fixture = await service.get_fixture(72065)

    if not fixture:
        raise RuntimeError("Fixture not found")

    normalizer = NormalizationService()
    snapshot = normalizer.normalize_fixture(fixture)

    print("Normalized deliveries:", len(snapshot["deliveries"]))
    print("Syncing to MySQL...")

    result = sync_fixture_snapshot(snapshot)

    print("\nDATABASE SYNC RESULT")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
