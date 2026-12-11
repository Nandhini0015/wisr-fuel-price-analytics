import pandas as pd
from pathlib import Path

folder = Path("data/historical_raw")

for file in sorted(folder.glob("*.csv")):
    df = pd.read_csv(file)

    if "Unnamed: 10" in df.columns:
        print(f"\nFile: {file.name}")
        print(df["Unnamed: 10"].value_counts(dropna=False).head())
        print("Non-null values:", df["Unnamed: 10"].notna().sum())