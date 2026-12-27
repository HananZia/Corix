
# Probe UN Comtrade API reporter codes for India, France, and Australia
from pathlib import Path
import os
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("UN_COMTRADE_API_KEY")

if not API_KEY:
    raise RuntimeError("UN_COMTRADE_API_KEY not found in .env")

URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"

headers = {
    "Ocp-Apim-Subscription-Key": API_KEY
}

tests = [
    ("India", 699),
    ("France", 251),
    ("Australia control", 36),
]

# Test wheat imports in 2023 for each candidate reporter code
for name, reporter_code in tests:
    params = {
        "reporterCode": reporter_code,
        "period": "2023",
        "partnerCode": 0,
        "cmdCode": "1001",
        "flowCode": "M",
        "maxrecords": 10,
    }

    print(f"\nTesting {name} ({reporter_code})")

    try:
        response = requests.get(
            URL,
            headers=headers,
            params=params,
            timeout=60
        )

        print("HTTP status:", response.status_code)

        try:
            result = response.json()
            print("Records:", result.get("count"))
            print("Error:", repr(result.get("error")))
            print("First record:", (
                result.get("data") or [None]
            )[0])
        except ValueError:
            print("Response:", response.text[:500])

    except requests.RequestException as exc:
        print("Request failed:", exc)
