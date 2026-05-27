# Cross-Dialect Patterns

> **Purpose**: Spark SQL, Athena (Trino), DuckDB, Iceberg SQL syntax differences and translation patterns
> **MCP Validated**: 2026-03-26 | Updated with DuckDB 1.3+, ASOF JOIN, time_bucket patterns

## When to Use

- Migrating queries between data platforms
- Writing portable SQL that works across Spark SQL, Athena, and DuckDB
- Translating Spark SQL syntax to Athena (Trino) or vice versa
- Leveraging DuckDB-specific features (QUALIFY, STRUCT, list comprehensions)

## Implementation

```sql
-- === DATE/TIME FUNCTIONS ===

-- Date truncation
-- Spark SQL:      DATE_TRUNC('MONTH', order_date)  -- or TRUNC(order_date, 'MM')
-- Athena (Trino): DATE_TRUNC('MONTH', order_date)
-- DuckDB:         DATE_TRUNC('MONTH', order_date)
-- Iceberg SQL:    DATE_TRUNC('MONTH', order_date)  -- via Spark or Trino engine

-- Date difference
-- Spark SQL:      DATEDIFF(end_date, start_date)
-- Athena (Trino): DATE_DIFF('DAY', start_date, end_date)
-- DuckDB:         DATE_DIFF('DAY', start_date, end_date)
-- Iceberg SQL:    Via engine syntax

-- Current timestamp
-- Spark SQL:      CURRENT_TIMESTAMP()
-- Athena (Trino): CURRENT_TIMESTAMP
-- DuckDB:         NOW() or CURRENT_TIMESTAMP
-- Iceberg SQL:    Via engine syntax


-- === STRING FUNCTIONS ===

-- String aggregation
-- Spark SQL:      COLLECT_LIST(col)  -- returns array, not string
-- Athena (Trino): LISTAGG(col, ', ') WITHIN GROUP (ORDER BY col)
-- DuckDB:         STRING_AGG(col, ', ' ORDER BY col)
-- Iceberg SQL:    Via engine syntax


-- === ARRAY OPERATIONS ===

-- Array creation
-- Spark SQL:      ARRAY(1, 2, 3)
-- Athena (Trino): ARRAY[1, 2, 3]
-- DuckDB:         [1, 2, 3]
-- Iceberg SQL:    Via engine syntax

-- Array unnest/flatten
-- Spark SQL:      SELECT EXPLODE(array_col) FROM table
-- Athena (Trino): SELECT val FROM table, UNNEST(array_col) AS t(val)
-- DuckDB:         SELECT UNNEST(array_col) FROM table
-- Iceberg SQL:    Via engine syntax


-- === QUALIFY (filter on window functions) ===
-- Supported: DuckDB
-- NOT supported: Spark SQL (OSS), Athena (Trino), PostgreSQL

-- DuckDB:
SELECT * FROM orders
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) = 1;

-- Spark SQL / Athena (Trino) workaround:
SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) AS rn
    FROM orders
) sub WHERE rn = 1;


-- === STRUCT / SEMI-STRUCTURED ===

-- Struct access
-- Spark SQL:      col.key
-- Athena (Trino): col.key
-- DuckDB:         col.key  or  col['key']
-- Iceberg SQL:    col.key (via engine)

-- JSON parsing
-- Spark SQL:      GET_JSON_OBJECT('{"a":1}', '$.a')
-- Athena (Trino): JSON_EXTRACT_SCALAR('{"a":1}', '$.a')
-- DuckDB:         '{"a":1}'::JSON->>'a'
-- Iceberg SQL:    Via engine syntax
```

## Configuration

| Feature | Spark SQL | Athena (Trino) | DuckDB | Iceberg SQL |
|---------|-----------|----------------|--------|-------------|
| QUALIFY | No | No | Yes | Via engine |
| STRUCT type | STRUCT | ROW | STRUCT | STRUCT |
| ARRAY type | ARRAY | ARRAY | LIST | ARRAY |
| MERGE | Yes | Yes (Iceberg connector) | Yes (0.10+) | Via engine |
| LATERAL JOIN | No | Yes | Yes | Via engine |
| Regex | RLIKE | REGEXP_LIKE | REGEXP_MATCHES | Via engine |

## ASOF JOIN (Temporal Lookups)

```sql
-- DuckDB: ASOF JOIN for time-series lookups
-- "What was the exchange rate as of each order timestamp?"
SELECT o.order_id, o.amount, o.order_ts, r.rate
FROM orders o
ASOF JOIN exchange_rates r
    ON o.currency = r.currency
   AND o.order_ts >= r.effective_ts;

-- Manual ASOF (Spark SQL, Athena — any dialect): LATERAL + LIMIT 1 or window
-- Spark SQL approach (window function):
SELECT order_id, amount, rate
FROM (
    SELECT o.order_id, o.amount, r.rate,
        ROW_NUMBER() OVER (
            PARTITION BY o.order_id
            ORDER BY r.effective_ts DESC
        ) AS rn
    FROM orders o
    JOIN exchange_rates r
        ON o.currency = r.currency
       AND o.order_ts >= r.effective_ts
) sub WHERE rn = 1;

-- Athena (Trino) approach: LATERAL + LIMIT 1
SELECT o.order_id, o.amount, r.rate
FROM orders o
CROSS JOIN LATERAL (
    SELECT rate FROM exchange_rates r
    WHERE r.currency = o.currency AND r.effective_ts <= o.order_ts
    ORDER BY r.effective_ts DESC LIMIT 1
) r;
```

## Time Bucketing

```sql
-- DuckDB: time_bucket for time-series aggregation
SELECT
    time_bucket(INTERVAL '15 minutes', reading_ts) AS bucket,
    AVG(value) AS avg_value
FROM sensor_readings
GROUP BY bucket
ORDER BY bucket;

-- Spark SQL: window function for structured streaming; for batch use DATE_TRUNC
SELECT
    DATE_TRUNC('HOUR', reading_ts) AS bucket,
    AVG(value) AS avg_value
FROM sensor_readings
GROUP BY bucket;

-- Athena (Trino): manual bucketing
SELECT
    DATE_TRUNC('MINUTE', reading_ts)
        - (MINUTE(reading_ts) % 15) * INTERVAL '1' MINUTE AS bucket,
    AVG(value) AS avg_value
FROM sensor_readings
GROUP BY 1;
```

## Example Usage

```sql
-- DuckDB-specific power features (1.3+)
-- List comprehension
SELECT [x * 2 FOR x IN [1, 2, 3, 4] IF x > 1];  -- [4, 6, 8]

-- Direct Parquet/CSV query
SELECT * FROM 's3://bucket/data/*.parquet' WHERE year = 2026;

-- COLUMNS expression (dynamic column selection)
SELECT COLUMNS('revenue_.*') FROM quarterly_report;

-- Lambda syntax (1.3+): single arrow deprecated, use parenthesized form
-- Old: list_transform([1,2,3], x -> x + 1)
-- New: list_transform([1,2,3], (x) -> x + 1)
```

## See Also

- [pivot-unpivot](../patterns/pivot-unpivot.md)
- [set-operations](../concepts/set-operations.md)
