
import asyncio
import logging

from services.live_match_poller import LiveMatchPoller


async def main():
    logging.basicConfig(level=logging.INFO)

    poller = LiveMatchPoller()

    print("Running one live polling cycle...\n")

    results = await poller.poll_once()

    if not results:
        print("No confirmed live matches found in this polling cycle.")
        print("This is normal when no match is currently live.")
        return

    for result in results:
        print("\nFixture:", result["fixture_id"])
        print("Event:", result["event"])
        print("Redis state:", result["match_state"])
        print("MySQL sync:", result["database_sync"])


if __name__ == "__main__":
    asyncio.run(main())
