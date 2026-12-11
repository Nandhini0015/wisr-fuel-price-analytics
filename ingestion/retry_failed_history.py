import requests
from pathlib import Path
import time

BASE_URL = (
    "https://warsydprdstafuelwatch.blob.core.windows.net/"
    "historical-reports/FuelWatchRetail-{month:02d}-{year}.csv"
)

OUTPUT_DIR = Path("data/historical_raw")

FAILED_FILES = [
    (11, 2009),
    (10, 2019)
]

for month, year in FAILED_FILES:
    filename = f"FuelWatchRetail-{month:02d}-{year}.csv"
    output_file = OUTPUT_DIR / filename
    url = BASE_URL.format(month=month, year=year)

    print(f"Retrying: {filename}")

    for attempt in range(1, 4):
        try:
            response = requests.get(url, timeout=(30, 180))
            response.raise_for_status()

            if "PUBLISH_DATE" not in response.text[:1000]:
                raise ValueError("Unexpected CSV format")

            temp_file = output_file.with_suffix(".tmp")
            temp_file.write_bytes(response.content)
            temp_file.replace(output_file)

            print(f"SUCCESS: {filename}")
            break

        except Exception as error:
            print(f"Attempt {attempt} failed: {error}")
            time.sleep(5)
    else:
        print(f"FAILED: {filename}")