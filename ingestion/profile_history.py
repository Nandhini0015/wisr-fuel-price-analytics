
from pathlib import Path
import pandas as pd

folder = Path("data/historical_raw")
files = sorted(folder.glob("FuelWatchRetail-*.csv"))

total_rows = 0
all_products = set()
all_columns = set()
date_min = None
date_max = None
errors = []

for file in files:
    try:
        df = pd.read_csv(file)

        total_rows += len(df)
        all_columns.add(tuple(df.columns))

        if "PRODUCT_DESCRIPTION" in df.columns:
            all_products.update(
                df["PRODUCT_DESCRIPTION"].dropna().astype(str).unique()
            )

        if "PUBLISH_DATE" in df.columns:
            dates = pd.to_datetime(
                df["PUBLISH_DATE"],
                dayfirst=True,
                errors="coerce"
            )

            current_min = dates.min()
            current_max = dates.max()

            if pd.notna(current_min):
                date_min = min(date_min, current_min) if date_min else current_min

            if pd.notna(current_max):
                date_max = max(date_max, current_max) if date_max else current_max

        print(f"Processed: {file.name} | Rows: {len(df)}")

    except Exception as error:
        errors.append((file.name, str(error)))

print("\n========== HISTORICAL PROFILE ==========")
print("Files processed:", len(files))
print("Total records:", total_rows)
print("Minimum date:", date_min)
print("Maximum date:", date_max)
print("Different column structures:", len(all_columns))
print("Distinct products:", sorted(all_products))
print("Files with errors:", errors)
