
# Inspect saved Comtrade JSON responses for API errors on selected countries
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
JSON_DIR = ROOT / "data" / "raw" / "comtrade" / "world_json"

# Check each batch JSON for IND and FRA
for country in ["IND", "FRA"]:
    print("\n" + "=" * 60)
    print("COUNTRY:", country)
    print("=" * 60)

    for path in sorted(JSON_DIR.glob(f"{country}_*.json")):
        print("\nBatch:", path.stem)

        try:
            with path.open("r", encoding="utf-8") as f:
                response = json.load(f)

            print("Records:", response.get("count"))
            print("Elapsed time:", response.get("elapsedTime"))
            print("API error:", json.dumps(
                response.get("error"),
                indent=2
            ))

        except Exception as e:
            print("Could not read response:", e)

print("\nDiagnostic completed.")
