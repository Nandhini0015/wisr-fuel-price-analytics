
import requests
from pathlib import Path
from datetime import date

BASE_URL = (
    "https://warsydprdstafuelwatch.blob.core.windows.net/"
    "historical-reports/FuelWatchRetail-{month:02d}-{year}.csv"
)

OUTPUT_DIR = Path("data/historical_raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

START_YEAR = 2001
START_MONTH = 1


END_YEAR = 2026
END_MONTH = 12


def download_all_history():

    downloaded = 0
    skipped = 0
    unavailable = []
    failed = []

    for year in range(START_YEAR, END_YEAR + 1):

        first_month = START_MONTH if year == START_YEAR else 1
        last_month = END_MONTH if year == END_YEAR else 12

        for month in range(first_month, last_month + 1):

            filename = f"FuelWatchRetail-{month:02d}-{year}.csv"
            output_file = OUTPUT_DIR / filename

            if output_file.exists() and output_file.stat().st_size > 0:
                print(f"Already downloaded: {filename}")
                skipped += 1
                continue

            url = BASE_URL.format(month=month, year=year)

            print(f"Downloading: {filename}")

            try:
                response = requests.get(url, timeout=120)

                if response.status_code == 404:
                    print(f"Unavailable: {filename}")
                    unavailable.append(filename)
                    continue

                response.raise_for_status()

                if "PUBLISH_DATE" not in response.text[:1000]:
                    raise ValueError("Unexpected CSV format")

                # Save to a temporary file first.
                temp_file = output_file.with_suffix(".tmp")
                temp_file.write_bytes(response.content)
                temp_file.replace(output_file)

                print(f"Downloaded: {filename}")
                downloaded += 1

            except Exception as error:
                print(f"Failed: {filename}: {error}")
                failed.append(filename)

    print("\n========== DOWNLOAD SUMMARY ==========")
    print("New downloads:", downloaded)
    print("Already downloaded:", skipped)
    print("Unavailable:", len(unavailable))
    print("Failed:", len(failed))

    if unavailable:
        print("\nUnavailable months:")
        print(unavailable)

    if failed:
        print("\nFailed months:")
        print(failed)


if __name__ == "__main__":
    download_all_history()
