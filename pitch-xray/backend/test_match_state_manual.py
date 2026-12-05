
import asyncio
from copy import deepcopy

from services.live_data_service import LiveDataService
from services.normalization_service import NormalizationService
from services.match_state_service import MatchStateService, MatchStateError


async def main():
    live_service = LiveDataService()
    raw_fixture = await live_service.get_fixture(72065)

    normalized = NormalizationService().normalize_fixture(raw_fixture)

    print("Fixture:", normalized["fixture"]["id"])
    print("Original status:", normalized["fixture"]["status"])

    # TEST 1: Finished match must not open a prediction round.
    finished_coordinator = MatchStateService()

    finished_state = finished_coordinator.initialize_from_snapshot(
        normalized,
        allow_historical=True,
    )

    print("\nFinished match state:")
    print(finished_state)

    assert finished_state["match_phase"] == "FINISHED"
    assert finished_state["active_round_id"] is None

    try:
        finished_coordinator.submit_prediction("fan_101", "FOUR")
        raise AssertionError("Prediction was incorrectly accepted.")
    except MatchStateError:
        print("Finished match correctly rejects predictions.")

    # TEST 2: Create a clearly labelled simulated live fixture.
    simulated_live = deepcopy(normalized)
    simulated_live["fixture"]["status"] = "2nd innings"
    simulated_live["fixture"]["data_mode"] = "live"

    coordinator = MatchStateService()

    state = coordinator.initialize_from_snapshot(simulated_live)

    print("\nSimulated live match state:")
    print(state)

    assert state["match_phase"] == "LIVE"
    assert state["active_round_status"] == "OPEN"

    round_data = coordinator.active_round

    coordinator.submit_prediction("fan_101", "FOUR")
    coordinator.submit_prediction("fan_102", "SIX")

    # Simulate the next legal delivery being a FOUR.
    updated_fixture = deepcopy(simulated_live)

    previous_delivery = updated_fixture["deliveries"][-1]

    simulated_delivery = {
        **previous_delivery,
        "id": 99999999,
        "innings": round_data.innings,
        "is_legal": True,
        "is_wicket": False,
        "is_four": True,
        "is_six": False,
        "runs": {
            "raw": 4,
            "byes": 0,
            "leg_byes": 0,
            "total": 4,
        },
    }

    updated_fixture["deliveries"].append(simulated_delivery)

    result = coordinator.process_snapshot(updated_fixture)

    print("\nLive simulation settlement:")
    print(result)

    assert len(result["settlements"]) == 1
    assert coordinator.prediction_service.get_user_points("fan_101") == 10
    assert coordinator.prediction_service.get_user_points("fan_102") == 0

    # TEST 3: Same delivery must not settle twice.
    duplicate_result = coordinator.process_snapshot(updated_fixture)

    assert duplicate_result["new_deliveries"] == 0
    assert duplicate_result["settlements"] == []

    print("\nDuplicate delivery correctly ignored.")

    # TEST 4: A finished status must close the active round.
    finished_update = deepcopy(updated_fixture)
    finished_update["fixture"]["status"] = "Finished"
    finished_update["fixture"]["data_mode"] = "historical"

    finished_result = coordinator.process_snapshot(
        finished_update,
        allow_historical=True,
    )

    print("\nFinished match update:")
    print(finished_result)

    assert finished_result["game_status"] == "FINISHED"
    assert finished_result["state"]["active_round_status"] != "OPEN"

    try:
        coordinator.submit_prediction("fan_103", "SIX")
        raise AssertionError("Prediction was accepted after match completion.")
    except MatchStateError:
        print("Finished match correctly blocks new predictions.")

    print("\nALL MATCH LIFECYCLE TESTS PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
