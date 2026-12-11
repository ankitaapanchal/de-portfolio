
import duckdb
from pathlib import Path

# Read all raw cryptocurrency Parquet files
SRC = "read_parquet('data/raw/*.parquet', union_by_name=true)"

# Create the warehouse directory if it does not exist
Path("data/warehouse").mkdir(parents=True, exist_ok=True)

# Connect to a persistent DuckDB database
con = duckdb.connect("data/warehouse/finance.duckdb")

# --------------------------------------------------
# STAGING: Rename columns and remove duplicate keys
# --------------------------------------------------

con.sql(f"""
    CREATE OR REPLACE TABLE stg_coin_prices AS
    SELECT
        id AS coin_id,
        symbol,
        name,
        current_price,
        market_cap,
        total_volume,
        ingested_at
    FROM {SRC}
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY id, ingested_at
        ORDER BY ingested_at
    ) = 1
""")

# --------------------------------------------------
# DIMENSION: One row per cryptocurrency
# --------------------------------------------------

con.sql("""
    CREATE OR REPLACE TABLE dim_coin AS
    SELECT
        coin_id,
        symbol,
        name
    FROM stg_coin_prices
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY coin_id
        ORDER BY ingested_at DESC
    ) = 1
""")

# --------------------------------------------------
# FACT: One row per coin per snapshot
# --------------------------------------------------

con.sql("""
    CREATE OR REPLACE TABLE fct_prices AS
    SELECT
        coin_id,
        ingested_at,
        current_price,
        market_cap,
        total_volume
    FROM stg_coin_prices
""")

# --------------------------------------------------
# BASIC TABLE COUNTS
# --------------------------------------------------

print("--- Dimension table ---")
# Count the number of distinct coin records in the dimension.
con.sql("""
        SELECT COUNT(*) AS coins
        FROM dim_coin
    """).show()

print("--- Fact table ---")

# Count the total number of price snapshot records.
con.sql("""
        SELECT COUNT(*) AS price_rows
        FROM fct_prices
    """).show()

# --------------------------------------------------
# EXERCISE 1: JOIN THE STAR SCHEMA
# -------------------------------------------------- 

print("--- Join table ---")
con.sql("""
        SELECT
            dc.name,
            dc.symbol,
            fp.current_price,
            fp.ingested_at
        FROM fct_prices AS fp
        JOIN dim_coin AS dc
            ON fp.coin_id = dc.coin_id
        ORDER BY
            fp.ingested_at DESC,
            fp.coin_id
        LIMIT 5
    """).show()

# --------------------------------------------------
# EXERCISE 2: GRAIN TEST / DUPLICATE CHECK
# --------------------------------------------------

print("--- Grain test ---")
con.sql("""
        SELECT
            coin_id,
            ingested_at,
            COUNT(*) AS duplicate_count
        FROM fct_prices
        GROUP BY
            coin_id,
            ingested_at
        HAVING COUNT(*) > 1
    """).show()

# --------------------------------------------------
# EXERCISE 3: DAILY AVERAGE PRICE
# --------------------------------------------------

print("--- Analytics on the mart ---")
# DATE_TRUNC('day', ingested_at) removes the time portion
# AVG calculates the average of the collected price snapshots
# for each coin on each calendar day.
con.sql("""
        SELECT
            coin_id,
            CAST(DATE_TRUNC('day', ingested_at) AS DATE) AS per_day,
            ROUND(AVG(current_price), 2) AS avg_price
        FROM fct_prices
        GROUP BY
            coin_id,
            CAST(DATE_TRUNC('day', ingested_at) AS DATE)
        ORDER BY
            coin_id,
            per_day
    """).show()

# Always close the database connection,
# even if one of the queries above raises an error.
con.close()