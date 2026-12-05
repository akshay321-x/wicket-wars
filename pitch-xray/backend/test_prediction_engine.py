
from services.prediction_service import (
    PredictionService,
    PredictionError,
)

engine = PredictionService()

# 1. Open a round for the next delivery.
round_data = engine.open_round(
    fixture_id=72065,
    innings=1,
    target_sequence=1,
)

print("Round opened:", round_data.id)
print("Round status:", round_data.status)

# 2. Two fans submit predictions.
engine.submit_prediction(
    round_id=round_data.id,
    user_id="fan_101",
    choice="FOUR",
)

engine.submit_prediction(
    round_id=round_data.id,
    user_id="fan_102",
    choice="SIX",
)

print("\nBoth predictions submitted and locked.")

# 3. Actual delivery arrives: a FOUR.
actual_delivery = {
    "id": 12015183,
    "fixture_id": 72065,
    "innings": 1,
    "runs": {"raw": 4, "byes": 0, "leg_byes": 0, "total": 4},
    "is_legal": True,
    "is_wicket": False,
    "is_four": True,
    "is_six": False,
}

# 4. Settle the round.
result = engine.settle_round(
    round_id=round_data.id,
    delivery=actual_delivery,
    delivery_sequence=1,
)

print("\nSettlement result:")
for item in result["results"]:
    print(item)

# 5. Display fan points.
print("\nFan 101 points:", engine.get_user_points("fan_101"))
print("Fan 102 points:", engine.get_user_points("fan_102"))

assert engine.get_user_points("fan_101") == 10
assert engine.get_user_points("fan_102") == 0
assert round_data.status == "SETTLED"

# 6. Confirm duplicate settlement is rejected.
try:
    engine.settle_round(
        round_id=round_data.id,
        delivery=actual_delivery,
        delivery_sequence=1,
    )
    raise AssertionError("Duplicate settlement was incorrectly allowed.")
except PredictionError:
    print("\nDuplicate settlement correctly rejected.")

print("\nALL PREDICTION ENGINE TESTS PASSED!")
