
import json

from services.normalization_service import NormalizationService


with open("fixture_response.json", "r", encoding="utf-8") as file:
    response = json.load(file)

fixture = response.get("data", response)

normalizer = NormalizationService()
result = normalizer.normalize_fixture(fixture)

print("\nFIXTURE:")
print(result["fixture"])

print("\nINNINGS VALIDATION:")
for innings in result["validation"]["innings"]:
    print(innings)

print("\nOVERALL VALIDATION:")
print(result["validation"])

print("\nDELIVERY COUNT:", len(result["deliveries"]))

print("\nFIRST NORMALIZED DELIVERY:")
print(json.dumps(result["deliveries"][0], indent=2))
