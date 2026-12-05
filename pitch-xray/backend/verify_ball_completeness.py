
import json
from collections import defaultdict, Counter


with open("fixture_response.json", encoding="utf-8") as f:
    fixture = json.load(f)["data"]

innings = defaultdict(list)

for delivery in fixture.get("balls", []):
    innings[delivery.get("scoreboard")].append(delivery)


for innings_id, deliveries in innings.items():

    print("\n" + "=" * 55)
    print("INNINGS:", innings_id)
    print("=" * 55)

    print("Records:", len(deliveries))

    # Inspect ball-number range
    labels = [d.get("ball") for d in deliveries]

    print("First label:", min(labels) if labels else None)
    print("Last label:", max(labels) if labels else None)

    # Count records per over
    over_counts = Counter(
        int(float(d["ball"]))
        for d in deliveries
        if d.get("ball") is not None
    )

    print("\nRecords per over:")

    for over in sorted(over_counts):
        print(f"Over {over}: {over_counts[over]} records")

    # Compare delivery IDs and API order
    print("\nFirst 5 IDs:", [
        d.get("id") for d in deliveries[:5]
    ])

    print("Last 5 IDs:", [
        d.get("id") for d in deliveries[-5:]
    ])

    # Runs and legal deliveries
    total_runs = sum(
        (d.get("score") or {}).get("runs", 0) or 0
        for d in deliveries
    )

    legal_balls = sum(
        (d.get("score") or {}).get("ball") is True
        for d in deliveries
    )

    print("\nDelivery runs:", total_runs)
    print("Legal balls:", legal_balls)

    # Check whether any expected over labels are absent
    missing_overs = [
        over for over in range(20)
        if over not in over_counts
    ]

    print("Missing over numbers:", missing_overs)


print("\n========== API RESPONSE METADATA ==========")

for key in fixture.keys():
    if "ball" in key.lower():
        print(key, type(fixture[key]).__name__)
