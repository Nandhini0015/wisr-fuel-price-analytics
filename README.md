WA Fuel Price Analytics

Technical Assessment | Python | Snowflake | dbt | SQL

1. Project Overview

This project implements an end-to-end data engineering solution to ingest, transform, enrich, and analyse Western Australia's FuelWatch fuel price data.

Historical FuelWatch CSV files and live API data are ingested into Snowflake using Python. dbt is used to transform the data through Bronze, Silver, and Gold layers, build dimensional models, implement data quality tests, and create reporting-ready views.

Australian Business Register (ABR) data is also used to enrich FuelWatch business information.

2. Technology Stack

Python: Data extraction, ingestion, CSV/XML processing and validation.

Snowflake: Data warehouse and storage.

dbt Core: Data transformation, dimensional modelling and testing.

SQL: Data validation and analytical reporting.

GitHub: Version control.

3. Data Sources

Source

Description

FuelWatch Historical CSV

Historical monthly fuel price records from 2001 onwards

FuelWatch Live API

Current fuel prices, products, businesses and locations

ABR Bulk Extract

Business information and ABN enrichment using XML data

4. Architecture

Historical CSV     Live API       ABR XML
      |               |              |
      +---------------+--------------+
                      |
                Python Ingestion
                      |
                      v
                BRONZE LAYER
                  Snowflake
                      |
                      v
                 SILVER LAYER
                    dbt
           Standardisation and Cleaning
           Product Mapping and Validation
           Historical + Live Data Union
                      |
                      v
                  GOLD LAYER
                    dbt
             Dimension and Fact Models
                      |
                      v
              REPORTING / SEMANTIC
             Daily Fuel Price Summary
                      |
                      v
               Business Analytics

5. Data Modelling

The project follows a medallion architecture.

Bronze

Stores raw historical FuelWatch data, live API observations, ABR matching results, and ingestion audit information.

Silver

Standardises fuel product descriptions, combines historical and live records, flags invalid prices, and prepares ABR matching data.

Gold

Dimensions

DIM_DATE

DIM_PRODUCT

DIM_LOCATION

DIM_BUSINESS

Fact

FACT_FUEL_PRICE

The fact table represents individual fuel price observations associated with date, product, location, and business dimensions.

6. Semantic and Reporting Layer

The Gold reporting view is:

VW_DAILY_FUEL_PRICE_SUMMARY

It aggregates valid fuel prices by reporting date, standardised product, state, and location.

Key measures:

Measure

Description

AVG_PRICE

Average valid fuel price

MIN_PRICE

Lowest valid fuel price

MAX_PRICE

Highest valid fuel price

PRICE_OBSERVATIONS

Number of valid observations

BUSINESS_COUNT

Distinct business dimension records

PREVIOUS_REPORTED_AVG_PRICE

Previous available reporting-date average

PRICE_CHANGE_FROM_PREVIOUS_REPORT

Difference from previous reported average

The reporting layer supports location comparisons, product coverage, and fuel price movement analysis.

7. ABR Business Enrichment

ABR XML bulk extract data was processed using Python and matched against FuelWatch business records using normalised business names and state.

Matching results:

Metric

Result

Candidate matches

456

Unique ABNs

247

Matched trading names

384

High-confidence matches

329

Medium-confidence matches

8

Low-confidence matches

119

These are candidate matches, not verified ownership relationships. A single ABN may relate to multiple outlets, and ABR registered addresses may differ from FuelWatch outlet addresses.

The ABR bulk extract was used because web-service registration was unavailable during development.

8. Data Quality and Validation

Validation was performed across ingestion, transformation, and reporting.

Historical records loaded: 22,688,790.

Live API records in Bronze: 4,356.

Combined Silver records: 22,693,146.

Gold fact records: 22,693,146.

Invalid historical price records: 5, retained and flagged.

Fact-to-dimension relationship checks: zero missing keys.

dbt test results:

Result

Count

Total tests

26

Passed

26

Failed

0

The reporting view and price movement calculations were also validated using Snowflake SQL queries.

9. Project Structure

wisr-fuel-price-analytics/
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
│   ├── dbt_project.yml
│   └── README.md
│
├── ingestion/
│   ├── download_fuelwatch_history.py
│   ├── fuelwatch_extract.py
│   ├── load_historical_to_snowflake.py
│   ├── load_live_to_snowflake.py
│   ├── load_abr_to_snowflake.py
│   ├── match_abr_bulk.py
│   └── validation scripts
│
├── sql/
├── screenshots/
├── requirements.txt
├── .gitignore
└── README.md

10. Setup and Execution

Prerequisites: Python 3.10+, Snowflake account, dbt Core, and dbt Snowflake adapter.

Install dependencies:

pip install -r requirements.txt

Configure Snowflake credentials in a local .env file. Do not commit credentials to GitHub.

Navigate to the dbt project:

cd dbt_project

Validate the connection:

dbt debug

Run models:

dbt run

Run tests:

dbt test

Python ingestion scripts are available in the ingestion/ directory.

11. Limitations

Historical data does not provide a stable station identifier.

The fact key is a composite hash rather than a source-generated permanent identifier.

Live API station identifiers may vary across reporting dates.

ABR matching does not confirm legal ownership.

Invalid historical prices are retained and flagged.

The current fact model is table-materialized; incremental processing and late-arriving correction handling are potential improvements.

Business count represents distinct business dimension records, not a verified physical station count.

12. AI Usage Disclosure

ChatGPT was used as an AI assistance tool, primarily for Python implementation support, troubleshooting, and improving parts of the ingestion and data-processing scripts.

The solution design, data modelling decisions, SQL transformations, business logic, and validation results were reviewed and verified by me. AI-generated suggestions were evaluated, modified where necessary, and tested against actual Snowflake data.

I take responsibility for the final implementation and can explain the design decisions and code.