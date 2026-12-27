
# Inspect failed or empty Comtrade batch CSVs and their raw JSON responses
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]

BATCH_DIR = ROOT / "data" / "raw" / "comtrade" / "world_batches"
JSON_DIR = ROOT / "data" / "raw" / "comtrade" / "world_json"

COUNTRIES = ["IND", "FRA"]

print("=" * 65)
print("NEXUS360 - FAILED COMTRADE BATCH INSPECTION")
print("=" * 65)

# Check each batch CSV and matching JSON response for target countries
for country in COUNTRIES:

    print(f"\n{'=' * 65}")
    print(f"COUNTRY: {country}")
    print("=" * 65)

    csv_files = sorted(BATCH_DIR.glob(f"{country}_*.csv"))

    if not csv_files:
        print("No CSV batch files found.")

    for csv_file in csv_files:

        batch_name = csv_file.stem

        print(f"\nBatch: {batch_name}")
        print("CSV size:", csv_file.stat().st_size, "bytes")

        try:
            content = csv_file.read_text(
                encoding="utf-8-sig",
                errors="replace"
            )
            print("CSV content:", repr(content[:250]))
        except Exception as error:
            print("CSV read error:", error)

        # Find corresponding JSON response
        possible_json = [
            JSON_DIR / f"{batch_name}.json",
            JSON_DIR / f"{batch_name}_response.json"
        ]

        json_file = next(
            (p for p in possible_json if p.exists()),
            None
        )

        if json_file is None:
            print("JSON response: NOT FOUND")

            # Search for a matching JSON filename
            matches = list(JSON_DIR.glob(f"*{batch_name}*"))

            for match in matches:
                print("Possible JSON:", match.name)

            continue

        print("JSON file:", json_file.name)

        try:
            with json_file.open(
                "r",
                encoding="utf-8"
            ) as file:
                response = json.load(file)

            print("JSON keys:", list(response.keys()))
            print("Returned records:", len(response.get("data", [])))
            print("API messages:", response.get("messages"))
            print("API errors:", response.get("errors"))

        except Exception as error:
            print("JSON inspection error:", error)

print("\n" + "=" * 65)
print("INSPECTION FINISHED")
print("=" * 65)
