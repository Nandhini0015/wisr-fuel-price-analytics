
{{ config(materialized='table', schema='SILVER') }}

WITH source_data AS (

    SELECT
        ABN,
        ABN_STATUS,
        ENTITY_TYPE_CODE,
        ENTITY_TYPE,
        LEGAL_OR_MAIN_NAME AS ABR_MATCHED_NAME,
        MATCHED_NAME_TYPE,
        MATCHED_NAME_SOURCE,

        TRIM(FUELWATCH_TRADING_NAME) AS FUELWATCH_TRADING_NAME,
        TRIM(FUELWATCH_BRAND) AS FUELWATCH_BRAND,

        UPPER(
            REGEXP_REPLACE(
                TRIM(FUELWATCH_TRADING_NAME),
                '[^A-Z0-9]',
                ''
            )
        ) AS FUELWATCH_NAME_KEY,

        ABR_STATE,
        FUELWATCH_STATE,
        ABR_POSTCODE,
        GST_STATUS,
        RECORD_UPDATED_DATE,
        EXTRACT_DATE,
        MATCH_CONFIDENCE,
        MATCH_METHOD,
        LOADED_AT

    FROM {{ source('fuelwatch_bronze', 'raw_abr_matches') }}

),

ranked AS (

    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                ABN,
                FUELWATCH_NAME_KEY,
                UPPER(TRIM(COALESCE(FUELWATCH_BRAND, ''))),
                UPPER(TRIM(COALESCE(FUELWATCH_STATE, '')))
            ORDER BY
                CASE MATCH_CONFIDENCE
                    WHEN 'HIGH' THEN 1
                    WHEN 'MEDIUM' THEN 2
                    WHEN 'LOW' THEN 3
                    ELSE 4
                END,
                RECORD_UPDATED_DATE DESC
        ) AS MATCH_RANK

    FROM source_data

)

SELECT
    ABN,
    ABN_STATUS,
    ENTITY_TYPE_CODE,
    ENTITY_TYPE,
    ABR_MATCHED_NAME,
    MATCHED_NAME_TYPE,
    MATCHED_NAME_SOURCE,
    FUELWATCH_TRADING_NAME,
    FUELWATCH_BRAND,
    FUELWATCH_NAME_KEY,
    ABR_STATE,
    FUELWATCH_STATE,
    ABR_POSTCODE,
    GST_STATUS,
    RECORD_UPDATED_DATE,
    EXTRACT_DATE,
    MATCH_CONFIDENCE,
    MATCH_METHOD,
    LOADED_AT

FROM ranked
WHERE MATCH_RANK = 1
