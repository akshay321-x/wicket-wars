
import logging
from typing import Any

import httpx

from config import settings

logger = logging.getLogger(__name__)


class SportmonksAPIError(Exception):
    """Raised when the Sportmonks API request fails."""


class SportmonksClient:

    def __init__(self):
        self.api_token = settings.SPORTMONKS_API_TOKEN
        self.base_url = settings.SPORTMONKS_BASE_URL.rstrip("/")
        self.timeout = settings.API_TIMEOUT

        if not self.api_token:
            raise ValueError(
                "SPORTMONKS_API_TOKEN is missing from the .env file"
            )

    async def _get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        request_params = {"api_token": self.api_token}

        if params:
            request_params.update(params)

        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.get(
                    url,
                    params=request_params,
                )

                if response.status_code == 401:
                    raise SportmonksAPIError(
                        "Invalid Sportmonks API token."
                    )

                if response.status_code == 403:
                    raise SportmonksAPIError(
                        "API access denied. Check your subscription coverage."
                    )

                if response.status_code == 429:
                    raise SportmonksAPIError(
                        "Sportmonks API rate limit exceeded."
                    )

                response.raise_for_status()

                return response.json()

        except SportmonksAPIError:
            raise

        except httpx.HTTPStatusError as error:
            logger.error(
                "Sportmonks HTTP error: status=%s body=%s",
                error.response.status_code,
                error.response.text[:2000],
            )

            raise SportmonksAPIError(
                f"Sportmonks HTTP {error.response.status_code}: "
                f"{error.response.text[:1000]}"
            ) from error

        except httpx.TimeoutException as error:
            raise SportmonksAPIError(
                "Sportmonks request timed out."
            ) from error

        except httpx.RequestError as error:
            raise SportmonksAPIError(
                "Unable to connect to Sportmonks."
            ) from error

        except ValueError as error:
            raise SportmonksAPIError(
                "Sportmonks returned an invalid JSON response."
            ) from error

    async def get_live_scores(self):
        return await self._get(
            "livescores",
            {
                "include": (
                    "localteam,visitorteam,balls,batting,"
                    "bowling,lineup,runs,venue"
                )
            },
        )

    async def get_fixture_details(self, fixture_id: int):
        return await self._get(
            f"fixtures/{fixture_id}",
            {
                "include": (
                    "balls,batting,bowling,runs,venue,"
                    "lineup,localteam,visitorteam,"
                    "league,season"
                )
            },
        )

    async def get_fixtures_between(
        self,
        start_date: str,
        end_date: str,
        page: int = 1,
    ):
        return await self._get(
            "fixtures",
            {
                "filter[starts_between]": f"{start_date},{end_date}",
                "include": "localteam,visitorteam,league,season",
                "page": page,
            },
        )
