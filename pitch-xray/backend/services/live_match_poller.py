import asyncio
import logging

from services.live_data_service import LiveDataService
from services.normalization_service import NormalizationService
from services.match_state_service import MatchStateService
from services.database_sync_service import sync_fixture_snapshot

from database.redis_state import (
    save_match_state,
    publish_match_update,
)

from config import settings


logger = logging.getLogger("pitch_xray.poller")


class LiveMatchPoller:
    def __init__(self):
        self.live_data = LiveDataService()
        self.normalizer = NormalizationService()

        # One independent state tracker per active fixture.
        self.match_states = {}

        self.poll_interval = max(
            5, settings.SPORTMONKS_POLL_INTERVAL
        )

        self.running = False
        self.last_fingerprints = {}

        self.live_statuses = MatchStateService.LIVE_STATUSES
        self.break_statuses = MatchStateService.BREAK_STATUSES
        self.finished_statuses = MatchStateService.FINISHED_STATUSES
        self.not_started_statuses = MatchStateService.NOT_STARTED_STATUSES

    @staticmethod
    def _fixture_id(item):
        if not isinstance(item, dict):
            return None

        value = item.get("id") or item.get("fixture_id")

        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _fingerprint(snapshot):
        fixture = snapshot["fixture"]
        deliveries = snapshot.get("deliveries", [])
        innings = snapshot.get("innings", [])

        latest_id = (
            str(deliveries[-1]["id"]) if deliveries else None
        )

        innings_state = tuple(
            (
                item.get("inning"),
                item.get("total_runs"),
                item.get("wickets"),
                item.get("legal_balls"),
            )
            for item in innings
        )

        return (
            fixture.get("status"),
            latest_id,
            len(deliveries),
            innings_state,
        )

    def _prepare_snapshot(self, raw_fixture):
        snapshot = self.normalizer.normalize_fixture(raw_fixture)

        status = str(
            snapshot["fixture"].get("status") or ""
        ).strip().lower()

        known_statuses = (
            self.live_statuses
            | self.break_statuses
            | self.finished_statuses
            | self.not_started_statuses
        )

        # "live" here means a recognized provider status, not necessarily
        # a currently active innings. MatchStateService checks the phase.
        if status in known_statuses:
            snapshot["fixture"]["data_mode"] = "live"
        else:
            snapshot["fixture"]["data_mode"] = "check_status"

        return snapshot, status

    def _sync_if_changed(self, fixture_id, snapshot):
        fingerprint = self._fingerprint(snapshot)

        if self.last_fingerprints.get(fixture_id) == fingerprint:
            return None

        # Persist the delivery before MatchStateService attempts settlement.
        sync_result = sync_fixture_snapshot(snapshot)

        self.last_fingerprints[fixture_id] = fingerprint

        return sync_result

    async def poll_once(self):
        """
        Discover fixtures, fetch authoritative data, persist changes,
        process prediction rounds and publish state updates.
        """
        discovered = await self.live_data.get_live_matches()

        fixture_ids = {
            fixture_id
            for fixture_id in (
                self._fixture_id(item) for item in discovered
            )
            if fixture_id is not None
        }

        # Continue checking fixtures already being tracked.
        fixture_ids.update(self.match_states.keys())

        results = []

        for fixture_id in sorted(fixture_ids):
            try:
                raw_fixture = await self.live_data.get_fixture(
                    fixture_id
                )

                if not raw_fixture:
                    continue

                snapshot, status = self._prepare_snapshot(raw_fixture)

                phase_is_live = status in self.live_statuses
                phase_is_break = status in self.break_statuses
                phase_is_finished = status in self.finished_statuses
                phase_is_scheduled = status in self.not_started_statuses

                state_service = self.match_states.get(fixture_id)

                # Unknown statuses fail closed.
                if not (
                    phase_is_live
                    or phase_is_break
                    or phase_is_finished
                    or phase_is_scheduled
                ):
                    if state_service and state_service.initialized:
                        state_service._expire_active_round()
                        state_service.match_status = status or "UNKNOWN"
                        state_service.match_phase = "UNKNOWN"

                    logger.warning(
                        "Fixture %s has unknown status: %s",
                        fixture_id,
                        status,
                    )
                    continue

                # Do not initialize prediction state for scheduled fixtures.
                if state_service is None and not (
                    phase_is_live or phase_is_break
                ):
                    continue

                # STEP 1: Sync MySQL before prediction processing.
                sync_result = self._sync_if_changed(
                    fixture_id,
                    snapshot,
                )

                # STEP 2: Initialize or process prediction state.
                if state_service is None:
                    state_service = MatchStateService()
                    self.match_states[fixture_id] = state_service

                    state = state_service.initialize_from_snapshot(
                        snapshot,
                        allow_historical=False,
                    )

                    event = {
                        "event": "match_initialized",
                        "fixture_id": fixture_id,
                        "state": state,
                    }

                else:
                    event = state_service.process_snapshot(
                        snapshot,
                        allow_historical=False,
                    )

                # STEP 3: Save the latest match state in Redis.
                redis_state = save_match_state(snapshot)

                update_payload = {
                    "fixture_id": fixture_id,
                    "event": event,
                    "match_state": redis_state,
                    "database_sync": sync_result,
                }

                # STEP 4: Publish updates to connected clients.
                publish_match_update(
                    fixture_id,
                    update_payload,
                )

                results.append(update_payload)

                logger.info(
                    "Fixture %s processed: status=%s phase=%s",
                    fixture_id,
                    status,
                    (
                        state_service.match_phase
                        if state_service.initialized
                        else "NOT_INITIALIZED"
                    ),
                )

                # Finished fixtures are persisted and published,
                # then removed from active polling.
                if phase_is_finished:
                    self.match_states.pop(fixture_id, None)
                    self.last_fingerprints.pop(fixture_id, None)

            except Exception:
                logger.exception(
                    "Failed to process fixture %s",
                    fixture_id,
                )

        return results

    async def run_forever(self):
        if self.running:
            logger.warning("Poller is already running.")
            return

        self.running = True

        logger.info(
            "Pitch X-Ray poller started. Interval: %s seconds",
            self.poll_interval,
        )

        try:
            while self.running:
                try:
                    await self.poll_once()
                except Exception:
                    logger.exception("Poll cycle failed.")

                await asyncio.sleep(self.poll_interval)

        finally:
            self.running = False
            logger.info("Pitch X-Ray poller stopped.")

    def stop(self):
        self.running = False