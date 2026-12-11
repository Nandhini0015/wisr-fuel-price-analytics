
import pandas as pd

df = pd.read_csv("data/fuelwatch_raw.csv")

print("=" * 50)
print("FUELWATCH DATA VALIDATION")
print("=" * 50)

# 1. Total records
print("\n1. Total records:", len(df))

# 2. Unique stations
print("\n2. Unique stations:",
      df["station_id"].nunique())

# 3. Product distribution
print("\n3. Product distribution:")
print(df["product"].value_counts(dropna=False))

# 4. Missing values
print("\n4. Missing values:")
print(df.isnull().sum())

# 5. Price validation
print("\n5. Invalid prices:")
print(df[
    (df["price"].isna()) |
    (df["price"] <= 0) |
    (df["price"] > 500)
])

# 6. Duplicate validation
print("\n6. Duplicate business keys:")

duplicates = df.duplicated(
    subset=[
        "station_id",
        "product_code",
        "effective_date"
    ],
    keep=False
)

print(df[duplicates])

# 7. Price statistics
print("\n7. Price statistics:")
print(df["price"].describe())

# 8. Suburb coverage
print("\n8. Unique suburbs:",
      df["suburb"].nunique())

# 9. Effective dates
print("\n9. Effective dates:")
print(df["effective_date"].value_counts())

print("\nVALIDATION COMPLETED")
