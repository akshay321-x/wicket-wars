
from services.prediction_service import (
    classify_delivery,
    get_prediction_options,
)

# Test the actual normalized delivery you inspected.
four_delivery = {
    "id": 12015183,
    "fixture_id": 72065,
    "innings": 1,
    "runs": {"raw": 4, "byes": 0, "leg_byes": 0, "total": 4},
    "is_legal": True,
    "is_wicket": False,
    "is_four": True,
    "is_six": False,
}

# Test other possible outcomes.
test_deliveries = [
    (four_delivery, "FOUR"),
    ({"is_legal": True, "is_wicket": True, "is_four": False,
      "is_six": False, "runs": {"total": 0}}, "WICKET"),
    ({"is_legal": True, "is_wicket": False, "is_four": False,
      "is_six": True, "runs": {"total": 6}}, "SIX"),
    ({"is_legal": True, "is_wicket": False, "is_four": False,
      "is_six": False, "runs": {"total": 0}}, "DOT"),
    ({"is_legal": True, "is_wicket": False, "is_four": False,
      "is_six": False, "runs": {"total": 2}}, "RUNS"),
    ({"is_legal": False, "is_wicket": False, "is_four": False,
      "is_six": False, "runs": {"total": 1}}, None),
]

for delivery, expected in test_deliveries:
    actual = classify_delivery(delivery)
    print(f"Expected: {expected}, Actual: {actual}")
    assert actual == expected

print("\nAll prediction classification tests passed!")
print("\nAvailable prediction options:")
for option in get_prediction_options():
    print(option)
