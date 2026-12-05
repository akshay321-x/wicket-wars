import asyncio
import json

from services.live_data_service import LiveDataService
from services.normalization_service import NormalizationService


async def main():
    live_service = LiveDataService()
    fixture = await live_service.get_fixture(72065)

    normalized = NormalizationService().normalize_fixture(fixture)

    first_delivery = normalized["deliveries"][0]

    print(json.dumps(first_delivery, indent=4))


if __name__ == "__main__":
    asyncio.run(main())