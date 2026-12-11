
from pathlib import Path
import pandas as pd

folder = Path("data/historical_raw")

reference_columns = None
column_groups = {}

for file in sorted(folder.glob("FuelWatchRetail-*.csv")):
    columns = tuple(pd.read_csv(file, nrows=0).columns)

    column_groups.setdefault(columns, []).append(file.name)

print("\n========== COLUMN VARIATIONS ==========")

for index, (columns, filenames) in enumerate(column_groups.items(), 1):
    print(f"\nSCHEMA VERSION {index}")
    print("Number of columns:", len(columns))
    print("Columns:", list(columns))
    print("Number of files:", len(filenames))
    print("Example files:", filenames[:5])

if len(column_groups) > 1:
    schemas = list(column_groups.keys())

    print("\n========== DIFFERENCES ==========")

    for index, columns in enumerate(schemas[1:], 2):
        print(f"\nDifference in schema version {index}:")
        print("Added columns:", set(columns) - set(schemas[0]))
        print("Missing columns:", set(schemas[0]) - set(columns))
