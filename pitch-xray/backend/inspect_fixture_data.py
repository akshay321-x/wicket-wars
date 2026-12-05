
import json
from pathlib import Path


FILE_PATH = Path("fixture_response.json")


def inspect_object(title, obj):

    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)

    if isinstance(obj, dict):

        for key, value in obj.items():

            if isinstance(value, dict):
                print(f"{key}: OBJECT")

            elif isinstance(value, list):
                print(f"{key}: LIST ({len(value)} items)")

            else:
                print(f"{key}: {value}")

    else:
        print(obj)


def main():

    if not FILE_PATH.exists():
        print("fixture_response.json not found!")
        return

    with open(FILE_PATH, encoding="utf-8") as file:
        response = json.load(file)

    fixture = response.get("data", response)

    # Competition and teams
    inspect_object("COMPETITION", fixture.get("league", {}))
    inspect_object("HOME TEAM", fixture.get("localteam", {}))
    inspect_object("AWAY TEAM", fixture.get("visitorteam", {}))

    # Inspect first ball
    balls = fixture.get("balls", [])

    print(f"\nTotal ball records: {len(balls)}")

    if balls:
        inspect_object("FIRST BALL RECORD", balls[0])

        if len(balls) > 1:
            inspect_object("SECOND BALL RECORD", balls[1])

    # Inspect batting
    batting = fixture.get("batting", [])

    if batting:
        inspect_object("FIRST BATTING RECORD", batting[0])

    # Inspect bowling
    bowling = fixture.get("bowling", [])

    if bowling:
        inspect_object("FIRST BOWLING RECORD", bowling[0])

    # Inspect runs
    runs = fixture.get("runs", [])

    if runs:
        inspect_object("FIRST INNINGS SCORE", runs[0])

    # Inspect lineup
    lineup = fixture.get("lineup", [])

    if lineup:
        inspect_object("FIRST LINEUP RECORD", lineup[0])


if __name__ == "__main__":
    main()
