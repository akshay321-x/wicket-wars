
import json
from pprint import pprint

with open("fixture_response.json", "r", encoding="utf-8") as file:
    data = json.load(file)

fixture = data.get("data", {})

print("\n========== SCOREBOARDS ==========")
pprint(fixture.get("scoreboards"), width=120)

print("\n========== RUNS ==========")
pprint(fixture.get("runs"), width=120)

print("\n========== FIXTURE SCORE FIELDS ==========")

for key, value in fixture.items():
    if any(word in key.lower() for word in ["run", "score", "wicket", "extra", "penalty"]):
        print(f"\n{key}:")
        pprint(value, width=120)
