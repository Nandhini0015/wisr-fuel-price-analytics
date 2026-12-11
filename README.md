# WA Fuel Price Analytics

## 1. Project Overview

This project builds an end-to-end fuel price analytics solution using Western Australia's FuelWatch data and Australian Business Register (ABR) business information.

The solution ingests historical fuel prices and live API data into Snowflake, transforms and models the data using dbt, enriches business information using ABR bulk extracts, and provides analytical reporting through a Gold reporting view.

**Key outcomes:**
- Loaded 22.69 million historical and live FuelWatch records.
- Integrated 456 ABR business-matching records.
- Built a Bronze, Silver and Gold data architecture.
- Created a dimensional model with four dimensions and one fact table.
- Developed a daily fuel price reporting view.
- Executed 26 selected dbt tests successfully.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data extraction, parsing and ingestion |
| Snowflake | Cloud data warehouse |
| SQL | Data transformation and validation |
| dbt Core | Data modelling, testing and documentation |
| Pandas | Data processing |
| Snowflake Connector | Loading data into Snowflake |
| Git and GitHub | Version control |
| Windows | Development environment |

## 3. Data Sources

### FuelWatch Historical Data
- Source: WA FuelWatch historical monthly CSV archive.
- 312 CSV files processed.
- 22,688,790 records loaded.
- Date coverage: 2001-01-03 to 2026-12-09.

### FuelWatch Live API
- API: https://fuelwatch.oss.bhodges.me/v1
- Extracted current fuel prices across seven fuel product types.
- Latest Bronze table count: 4,356 records.
- Date coverage: 2026-12-10 to 2026-12-11.

### Australian Business Register (ABR)
- Source: Weekly ABR bulk extract.
- XML files processed using streaming XML parsing.
- Matched FuelWatch business names against ABR business records using normalized business names and state.
- 456 candidate matches identified.

## 4. Architecture

The project follows a medallion architecture.

```text
             DATA SOURCES
                  |
       +----------+----------+
       |          |          |
   Historical   Live API    ABR XML
      CSV                    Files
       |          |          |
       +----------+----------+
                  |
             PYTHON ETL
                  |
                  v
           BRONZE LAYER
       Raw source data in Snowflake
                  |
                  v
            SILVER LAYER
       Cleaning and standardization
       Historical + live data union
       ABR business matching
                  |
                  v
             GOLD LAYER
          Dimension Tables
          - DIM_DATE
          - DIM_PRODUCT
          - DIM_LOCATION
          - DIM_BUSINESS

             FACT TABLE
          - FACT_FUEL_PRICE
                  |
                  v
          REPORTING VIEW
       VW_DAILY_FUEL_PRICE_SUMMARY
```

### Screenshot 01 – Bronze Tables

![Bronze table inventory](screenshots/01_snowflake_bronze.png)

### Screenshot 02 – Ingestion Validation

![Ingestion validation](screenshots/02_ingestion_validation.png)

### Screenshot 03 – dbt Lineage

![dbt lineage and dependencies](screenshots/03_dbt_lineage.png)

## 5. Data Ingestion and Loading Strategy

Python scripts handle source extraction, parsing and loading into Snowflake.

### Historical CSV ingestion
- Processes monthly CSV files.
- Loads data through a staging table before inserting into the Bronze table.
- Uses batch identifiers and an ETL audit table to support load tracking.
- Validates the number of records loaded.

### Live API ingestion
- Extracts current FuelWatch prices through the API.
- Supports all available products using the API's `expand=all` option.
- Loads records into Snowflake using `write_pandas`.
- Uses a MERGE operation with station ID, product code and effective date as the matching key.

### ABR XML ingestion
- Processes compressed XML files using Python's `zipfile` and `ElementTree.iterparse`.
- Uses streaming parsing to avoid loading the full XML dataset into memory.
- Matches normalized FuelWatch trading names with ABR business names and state.
- Loads candidate matches into the Bronze ABR table.

### Screenshot 04 – Gold Dimensions and Fact

![Gold dimensions and fact counts](screenshots/04_gold_dimensions_fact.png)

## 6. Data Modelling

### Bronze Layer

Stores source data with minimal transformation.

Main tables:
- RAW_FUELWATCH_HISTORICAL
- RAW_FUELWATCH_PRICES
- RAW_ABR_MATCHES
- ETL_LOAD_AUDIT

### Staging Layer

The Staging layer ingests and prepares raw source data for downstream transformations. It performs initial data type handling, column standardization, and basic data cleaning while retaining the source-level structure.

Models:
- STG_FUELWATCH_HISTORICAL
- STG_FUELWATCH_PRICES

### Silver Layer

Applies standardization and combines historical and live fuel price data.

Models:
- INT_FUELWATCH_PRICES
- INT_ABR_BUSINESS_MATCHES

Transformations include:
- Standardizing product descriptions.
- Combining historical and live records into a common structure.
- Handling historical product naming differences.
- Flagging invalid fuel prices.
- Preparing ABR candidate business matches.

### Gold Layer

The Gold layer contains a dimensional model.

| Model | Description |
|---|---|
| DIM_DATE | Date dimension |
| DIM_PRODUCT | Standardized fuel product dimension |
| DIM_LOCATION | FuelWatch location dimension |
| DIM_BUSINESS | Business and ABR enrichment dimension |
| FACT_FUEL_PRICE | Fuel price fact table |

**Fact table grain:** One fuel price observation per source record, represented by a composite fact key.

### Gold Model Validation

| Model | Records |
|---|---:|
| DIM_DATE | 9,505 |
| DIM_PRODUCT | 12 |
| DIM_LOCATION | 1,128 |
| DIM_BUSINESS | 3,457 |
| FACT_FUEL_PRICE | 22,693,146 |

### Screenshot 05 – Gold Reporting Summary

![Gold reporting summary](screenshots/05_reporting_summary.png)

## 7. ABR Business Enrichment

ABR business information is used to enrich FuelWatch trading names.

Matching approach:
1. Normalize business names.
2. Compare normalized names and state.
3. Retain candidate ABR matches and confidence information.
4. Select a preferred candidate for the business dimension.

### ABR Matching Results

| Metric | Result |
|---|---:|
| Total candidate matches | 456 |
| Unique ABNs | 247 |
| Unique FuelWatch business names | 384 |
| High confidence | 329 |
| Medium confidence | 8 |
| Low confidence | 119 |
| Active ABNs | 397 |
| Cancelled ABNs | 59 |

ABR matches are treated as candidate matches rather than definitive proof of business ownership. An ABN may be associated with multiple trading locations.

ABR registered addresses and FuelWatch outlet addresses are retained as distinct information.

### Screenshot 06 – ABR Matching Results

![ABR matching results](screenshots/07_abr_matching_results.png)

## 8. Reporting and Analytics

The Gold reporting view is:

`FUEL_ANALYTICS.GOLD.VW_DAILY_FUEL_PRICE_SUMMARY`

It provides daily fuel price metrics grouped by:
- Reporting date
- Standardized fuel product
- Product category
- State
- Location
- Area

Key measures:
- Price observations
- Business count
- Average price
- Minimum price
- Maximum price
- Previous reported average price
- Price change from previous reported date

Invalid prices are excluded from the reporting calculations.

The price movement calculation compares the previous available reporting date, which may not necessarily be the previous calendar day.

## 9. Data Quality and Validation

The solution includes validation at ingestion and transformation stages.

Checks performed:
- Source record counts.
- Date coverage.
- Duplicate composite fact keys.
- Dimension key uniqueness.
- Missing dimension key checks.
- Invalid price identification.
- ABR match counts and confidence distribution.
- dbt model tests.

### dbt Test Results

Selected Gold models were tested:

```bash
dbt test --select dim_date dim_product dim_location dim_business fact_fuel_price
```

Result:

```text
PASS=26
WARN=0
ERROR=0
SKIP=0
TOTAL=26
```

These results represent the selected models, not every test in the project.

### Screenshot 07 – dbt Test Results

![dbt test results](screenshots/06_dbt_test_results.png)

## 10. Project Structure

```text
wisr-fuel-price-analytics/
│
├── ingestion/
│   ├── download_fuelwatch_history.py
│   ├── fuelwatch_extract.py
│   ├── load_historical_to_snowflake.py
│   ├── load_live_to_snowflake.py
│   ├── load_abr_to_snowflake.py
│   ├── match_abr_bulk.py
│   └── validate_extract.py
│
├── dbt_project/
│   ├── macros/
│   ├── models/
│   │   ├── staging/
│   │   ├── silver/
│   │   └── gold/
│   │       ├── dimensions/
│   │       ├── facts/
│   │       └── reporting/
│   ├── tests/
│   ├── seeds/
│   └── dbt_project.yml
│
├── sql/
├── screenshots/
├── requirements.txt
├── .gitignore
└── README.md
```

## 11. Setup and Execution

### Prerequisites
- Python 3.x
- Snowflake account
- dbt Core
- Snowflake dbt adapter
- Git

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure Snowflake

Create a local `.env` file with the required Snowflake connection settings.

Do not commit credentials or the `.env` file to GitHub.

### Run ingestion scripts

Run the relevant Python scripts from the project root after configuring the environment.

### Run dbt models

```bash
cd dbt_project

dbt debug
dbt deps
dbt run
dbt test
```

### Generate dbt documentation

```bash
dbt docs generate
dbt docs serve
```

Open `http://localhost:8080` to inspect model documentation and dependencies.

## 12. Limitations and Trade-offs

- Historical and live data have different source structures and are standardized in Silver.
- Historical data does not provide a consistent station identifier across the entire date range.
- The live API station ID includes a date component, so it should not automatically be treated as a stable station identifier.
- Historical loading uses batch and file audit tracking; stronger file-level idempotency and content-hash controls would improve rerun safety.
- The live API MERGE currently inserts unmatched keys; same-key price corrections are not updated.
- ABR matching is based on business name and state and can produce ambiguous candidate matches.
- ABR registered addresses may not represent individual FuelWatch outlet locations.
- Fuel price units should be interpreted according to the source's product-specific conventions.

## 13. Future Improvements

- Implement incremental dbt models to reduce full-table rebuilds.
- Improve historical ingestion idempotency using file-level checksums and load status.
- Handle same-key live API price corrections through update logic.
- Introduce a stable station identifier strategy.
- Improve ABR matching with additional address and postcode validation.
- Add automated orchestration and monitoring.
- Add dashboard visualizations for fuel price trends and geographic comparisons.

## 14. AI Usage

AI tools were used as development assistants during the assessment.

**ChatGPT**
- Assisted with Python ingestion implementation and troubleshooting.
- Supported Snowflake SQL and dbt model debugging.
- Helped review validation queries and technical explanations.

**Claude**
- Assisted with README preparation.
- Helped organize project documentation and improve wording and structure.

AI-generated suggestions were reviewed and adapted to the project. Implementation details and validation results were checked against the actual project outputs.

## 15. Conclusion

This project demonstrates an end-to-end data engineering workflow using Python, Snowflake and dbt.

It combines large-scale historical data ingestion, live API integration, XML processing, business enrichment, dimensional modelling, data quality validation and analytical reporting in a structured medallion architecture.
