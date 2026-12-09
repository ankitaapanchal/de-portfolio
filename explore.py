import duckdb

con = duckdb.connect()

SRC = "read_parquet('data/raw/*.parquet', union_by_name=True)"

# Query 1: how many snapshots and coins do we have?

print("--- Q1: overview ---")
con.sql(f"""
    SELECT COUNT(*) AS total_rows,
           COUNT(DISTINCT id) AS coins,
           COUNT(DISTINCT ingested_at) AS snapshots
    FROM {SRC}
""").show()

# Query 2: price change between snapshots (CTE + LAG)
print("--- Q2: price change per snapshot ---")
con.sql(f"""
    WITH snapshots AS (
        SELECT id, current_price, ingested_at
        FROM {SRC}
    ),
    with_prev AS (
        SELECT
            id,
            ingested_at,
            current_price,
            LAG(current_price) OVER (
                PARTITION BY id ORDER BY ingested_at
            ) AS previous_price
        FROM snapshots
    )
    SELECT
        id,
        ingested_at,
        current_price,
        previous_price,
        ROUND(
            (current_price - previous_price) / NULLIF(previous_price, 0) * 100,
            4
        ) AS pct_change
    FROM with_prev
    WHERE id IN ('bitcoin', 'ethereum')
    ORDER BY id, ingested_at
""").show()

# Query 3: Latest price per coin

print("--- Q3: Latest price per coin ---")

con.sql(f"""
    WITH snapshots AS (
        SELECT id, current_price, ingested_at, 
        ROW_NUMBER() OVER (
                        PARTITION BY id ORDER BY ingested_at DESC
                    ) AS latest_price_rank
        FROM {SRC}
    )
    SELECT
        id,
        ingested_at,
        current_price
    FROM snapshots
    WHERE latest_price_rank = 1
    ORDER BY id
""").show()
 # OR
# Qualify is a simpler way to get the latest price per coin, using QUALIFY instead of a CTE and ROW_NUMBER().
con.sql(f"""
    SELECT
        id,
        ingested_at,
        current_price
    FROM {SRC}
    QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY ingested_at DESC) = 1  
    ORDER BY id
""").show()

# Query 4: Top 5 coins by market cap in the latest snapshot, using RANK().

print("--- Q4: Top 5 coins by market cap ---")

con.sql(f"""
    WITH latest_snapshot AS (
        SELECT id, current_price, market_cap,ingested_at
        FROM {SRC}
        WHERE ingested_at = (SELECT MAX(ingested_at) FROM {SRC}
        )
    ),
    ranked_coins AS (
        SELECT id, current_price, market_cap, ingested_at,
            RANK() OVER (ORDER BY market_cap DESC) AS market_cap_rank
        FROM latest_snapshot
    )
    SELECT id, current_price, market_cap, ingested_at, market_cap_rank
    FROM ranked_coins
    WHERE market_cap_rank <= 5
    ORDER BY market_cap_rank
""").show()


# Query 5: Duplicate check: find any (id, ingested_at) pair that appears more than once, using GROUP BY ... HAVING COUNT(*) > 1. 
print("--- Q5: Duplicate check ---")
con.sql(f"""
SELECT id, ingested_at, COUNT(*) AS n
FROM {SRC}
GROUP BY id, ingested_at
HAVING COUNT(*) > 1
""").show()