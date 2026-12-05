from typing import Any

from services.sportmonks_client import (
    SportmonksClient,
    SportmonksAPIError,
)


class LiveDataService:
    def __init__(self, client: SportmonksClient | None = None):
        self.client = client or SportmonksClient()

    @staticmethod
    def _extract_data(response: dict[str, Any]) -> Any:
        if not isinstance(response, dict):
            raise SportmonksAPIError(
                "Unexpected response format from Sportmonks."
            )

        if "data" not in response:
            raise SportmonksAPIError(
                "Sportmonks response does not contain a data field."
            )

        return response["data"]

    async def get_live_matches(self) -> list[dict[str, Any]]:
        response = await self.client.get_live_scores()
        data = self._extract_data(response)

        if data is None:
            return []

        if not isinstance(data, list):
            raise SportmonksAPIError(
                "Unexpected live matches data format."
            )

        return data

    async def get_fixture(self, fixture_id: int) -> dict[str, Any]:
        if fixture_id <= 0:
            raise ValueError("Fixture ID must be a positive integer.")

        response = await self.client.get_fixture_details(fixture_id)
        data = self._extract_data(response)

        if not isinstance(data, dict):
            raise SportmonksAPIError(
                "Unexpected fixture data format."
            )

        return data
