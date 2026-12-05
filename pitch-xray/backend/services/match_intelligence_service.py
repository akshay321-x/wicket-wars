
import asyncio
import json
import logging
import uuid

from typing import Any, Awaitable, Callable

from database.redis import redis_client
from services.ai_service import AIService
from services.analytics_service import AnalyticsService

logger = logging.getLogger(__name__)

CACHE_TTL = 6 * 60 * 60
LOCK_TTL = 30
LOCK_WAIT_SECONDS = 12
LOCK_POLL_INTERVAL = 0.25

LIVE_STATUSES = {
    "1st innings",
    "2nd innings",
    "live",
    "in progress",
}


class MatchIntelligenceService:
    """
    Coordinates shared AI insights for each match.

    One over insight is shared by all users for that over.
    One delivery clue is shared by all users for that prediction round.
    """

    def __init__(self):
        self.ai_service = AIService()

    # --------------------------------------------------
    # REDIS KEYS
    # --------------------------------------------------

    @staticmethod
    def _over_cache_key(fixture_id, innings, over_number):
        return (
            f"pitchxray:ai:over:"
            f"{fixture_id}:{innings}:{over_number}"
        )

    @staticmethod
    def _delivery_cache_key(
        fixture_id,
        innings,
        over_number,
        delivery_number,
    ):
        return (
            f"pitchxray:ai:delivery:"
            f"{fixture_id}:{innings}:"
            f"{over_number}:{delivery_number}"
        )

    @staticmethod
    def _lock_key(cache_key):
        return f"{cache_key}:lock"

    # --------------------------------------------------
    # REDIS CACHE HELPERS
    # --------------------------------------------------

    async def _read_cache(self, cache_key):
        try:
            cached = await asyncio.to_thread(
                redis_client.get,
                cache_key,
            )

            if not cached:
                return None

            return json.loads(cached)

        except Exception:
            logger.exception("Unable to read AI cache: %s", cache_key)
            return None

    async def _write_cache(self, cache_key, result):
        try:
            await asyncio.to_thread(
                redis_client.set,
                cache_key,
                json.dumps(result, ensure_ascii=False, default=str),
                ex=CACHE_TTL,
            )
        except Exception:
            logger.exception("Unable to write AI cache: %s", cache_key)

    async def _acquire_lock(self, lock_key, token):
        try:
            return await asyncio.to_thread(
                redis_client.set,
                lock_key,
                token,
                nx=True,
                ex=LOCK_TTL,
            )
        except Exception:
            logger.exception("Unable to acquire AI lock: %s", lock_key)
            return None

    async def _release_lock(self, lock_key, token):
        # Delete only if this process still owns the lock.
        release_script = """
        if redis.call("GET", KEYS[1]) == ARGV[1] then
            return redis.call("DEL", KEYS[1])
        end
        return 0
        """

        try:
            await asyncio.to_thread(
                redis_client.eval,
                release_script,
                1,
                lock_key,
                token,
            )
        except Exception:
            logger.exception("Unable to release AI lock: %s", lock_key)

    # --------------------------------------------------
    # SHARED CACHE + GENERATION
    # --------------------------------------------------

    async def _get_or_generate(
        self,
        cache_key: str,
        generator: Callable[[], Awaitable[dict[str, Any]]],
    ):
        # First check: avoid acquiring a lock for cached results.
        cached = await self._read_cache(cache_key)
        if cached is not None:
            return cached

        lock_key = self._lock_key(cache_key)
        token = str(uuid.uuid4())

        lock_acquired = await self._acquire_lock(lock_key, token)

        # Redis unavailable: generate without shared caching.
        # This fallback preserves availability but cannot guarantee
        # deduplication until Redis is reachable again.
        if lock_acquired is None:
            logger.warning(
                "Generating AI insight without Redis lock."
            )
            return await generator()

        # Another worker may already be generating this insight.
        if not lock_acquired:
            elapsed = 0

            while elapsed < LOCK_WAIT_SECONDS:
                await asyncio.sleep(LOCK_POLL_INTERVAL)
                elapsed += LOCK_POLL_INTERVAL

                cached = await self._read_cache(cache_key)
                if cached is not None:
                    return cached

            logger.warning(
                "Timed out waiting for shared AI generation: %s",
                cache_key,
            )
            return None

        try:
            # Recheck after acquiring the lock.
            cached = await self._read_cache(cache_key)
            if cached is not None:
                return cached

            result = await generator()

            if result is not None:
                await self._write_cache(cache_key, result)

            return result

        except Exception:
            logger.exception(
                "AI generation failed for cache key: %s",
                cache_key,
            )
            return None

        finally:
            await self._release_lock(lock_key, token)

    # --------------------------------------------------
    # CONTEXT ADAPTERS
    # --------------------------------------------------

    @staticmethod
    def _adapt_over_context(context):
        return {
            **context,
            "innings": context.get("current_innings"),
            "over_number": context.get("current_over"),
        }

    @staticmethod
    def _adapt_delivery_context(context):
        return {
            **context,
            "innings": context.get("current_innings"),
            "over_number": context.get("next_over"),
            "delivery_number": context.get("next_ball_number"),
        }

    # --------------------------------------------------
    # MAIN ORCHESTRATION
    # --------------------------------------------------

    async def get_match_intelligence(
        self,
        normalized_fixture: dict[str, Any],
    ):
        fixture = normalized_fixture.get("fixture") or {}
        fixture_id = fixture.get("id")
        status = str(fixture.get("status") or "").strip().lower()

        if not fixture_id:
            return {
                "status": "invalid_fixture",
                "over_insight": None,
                "delivery_clue": None,
            }

        # Do not generate prediction clues for upcoming or completed
        # fixtures, or during an innings break.
        if status not in LIVE_STATUSES:
            return {
                "status": "not_live",
                "fixture_id": fixture_id,
                "over_insight": None,
                "delivery_clue": None,
            }

        if not normalized_fixture.get("deliveries"):
            return {
                "status": "awaiting_deliveries",
                "fixture_id": fixture_id,
                "over_insight": None,
                "delivery_clue": None,
            }

        analytics = AnalyticsService.analyze_fixture(
            normalized_fixture
        )

        raw_over_context = AnalyticsService.build_over_context(
            normalized_fixture,
            analytics,
        )

        raw_delivery_context = AnalyticsService.build_delivery_context(
            normalized_fixture,
            analytics,
        )

        over_context = self._adapt_over_context(raw_over_context)
        delivery_context = self._adapt_delivery_context(
            raw_delivery_context
        )

        innings = delivery_context.get("innings")
        over_number = delivery_context.get("over_number")
        delivery_number = delivery_context.get("delivery_number")

        if innings is None or over_number is None:
            return {
                "status": "context_unavailable",
                "fixture_id": fixture_id,
                "over_insight": None,
                "delivery_clue": None,
            }

        # --------------------------------------------------
        # LEVEL 1: ONE STRATEGIC INSIGHT PER OVER
        # --------------------------------------------------

        over_key = self._over_cache_key(
            fixture_id,
            innings,
            over_number,
        )

        over_insight = await self._get_or_generate(
            over_key,
            lambda: self.ai_service.generate_over_insight(
                fixture,
                analytics,
                over_context,
            ),
        )

        if over_insight is None:
            return {
                "status": "over_insight_unavailable",
                "fixture_id": fixture_id,
                "over_insight": None,
                "delivery_clue": None,
            }

        # --------------------------------------------------
        # LEVEL 2: ONE CLUE PER UPCOMING DELIVERY
        # --------------------------------------------------

        delivery_clue = None

        if delivery_number is not None:
            delivery_key = self._delivery_cache_key(
                fixture_id,
                innings,
                over_number,
                delivery_number,
            )

            delivery_clue = await self._get_or_generate(
                delivery_key,
                lambda: self.ai_service.generate_delivery_clue(
                    fixture,
                    analytics,
                    over_insight,
                    delivery_context,
                ),
            )

        return {
            "status": (
                "ready" if delivery_clue is not None
                else "over_insight_ready"
            ),
            "fixture_id": fixture_id,
            "innings": innings,
            "over_number": over_number,
            "delivery_number": delivery_number,
            "over_insight": over_insight,
            "delivery_clue": delivery_clue,
        }
