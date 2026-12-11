
from pathlib import Path
import re
import csv
from collections import Counter

folder = Path("data/historical_raw")

pattern = re.compile(r"FuelWatchRetail-(\d{2})-(\d{4})\.csv$")

files = list(folder.glob("FuelWatchRetail-*.csv"))

downloaded = {}
invalid_files = []
empty_files = []

for file in files:
    match = pattern.match(file.name)

    if not match:
        continue

    month = int(match.group(1))
    year = int(match.group(2))

    if not 1 <= month <= 12:
        invalid_files.append(file.name)
        continue

    if file.stat().st_size == 0:
        empty_files.append(file.name)
        continue

    downloaded[(year, month)] = file

# Expected period: January 2001 to November 2026
expected = {
    (year, month)
    for year in range(2001, 2027)
    for month in range(1, 13)
    if (year, month) <= (2026, 11)
}

missing = sorted(expected - set(downloaded))
extra = sorted(set(downloaded) - expected)

print("\n========== HISTORY VALIDATION ==========")
print("Files found:", len(files))
print("Valid non-empty monthly files:", len(downloaded))
print("Expected monthly files:", len(expected))
print("Missing months:", len(missing))
print("Empty files:", len(empty_files))
print("Invalid filenames:", len(invalid_files))
print("Files outside expected period:", len(extra))

if missing:
    print("\nMissing files:")
    for year, month in missing:
        print(f"FuelWatchRetail-{month:02d}-{year}.csv")

if empty_files:
    print("\nEmpty files:", empty_files)

if invalid_files:
    print("\nInvalid filenames:", invalid_files)

if extra:
    print("\nExtra months:", extra)

if downloaded:
    sizes = [f.stat().st_size for f in downloaded.values()]
    print("\nTotal downloaded size (GB):",
          round(sum(sizes) / (1024 ** 3), 2))

print("\n========== VALIDATION COMPLETE ==========")
