
# Quick probe of UN Comtrade API for Bangladesh (reporter 50) 2023 total imports
from pathlib import Path
import os
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

API_KEY = os.getenv("UN_COMTRADE_API_KEY")

URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"

params = {
    "reporterCode": 50,
    "period": "2023",
    "partnerCode": 0,
    "cmdCode": "TOTAL",
    "flowCode": "M",
    "maxrecords": 10,
}

headers = {
    "Ocp-Apim-Subscription-Key": API_KEY
}

# Query Comtrade API and print status, count, and sample record
response = requests.get(
    URL,
    headers=headers,
    params=params,
    timeout=120
)

print("HTTP status:", response.status_code)

try:
    result = response.json()
    print("Records:", result.get("count"))
    print("API error:", repr(result.get("error")))
    print("First record:", (result.get("data") or [None])[0])
except ValueError:
    print(response.text[:1000])
