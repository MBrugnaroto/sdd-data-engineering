# Pivot / Unpivot

> **Purpose**: Cross-dialect PIVOT/UNPIVOT for Spark SQL, Athena (Trino), DuckDB, Iceberg SQL; dynamic pivot
> **MCP Validated**: 2026-03-26

## When to Use

- Converting rows to columns (pivot) for reporting
- Converting columns to rows (unpivot) for normalization
- Creating cross-tab reports from transactional data
- Dynamic pivot where column values are not known in advance

## Implementation

```sql
-- === PIVOT: rows → columns ===

-- Spark SQL
SELECT *
FROM monthly_revenue
PIVOT (SUM(revenue) FOR month IN ('Jan', 'Feb', 'Mar', 'Apr'));

-- DuckDB
PIVOT monthly_revenue
ON month IN ('Jan', 'Feb', 'Mar', 'Apr')
USING SUM(revenue)
GROUP BY product;

-- Athena (Trino) — no native PIVOT; use CASE WHEN
SELECT
    product,
    SUM(CASE WHEN month = 'Jan' THEN revenue END) AS jan_rev,
    SUM(CASE WHEN month = 'Feb' THEN revenue END) AS feb_rev,
    SUM(CASE WHEN month = 'Mar' THEN revenue END) AS mar_rev,
    SUM(CASE WHEN month = 'Apr' THEN revenue END) AS apr_rev
FROM monthly_revenue
GROUP BY product;

-- Manual pivot (any dialect — CASE WHEN)
SELECT
    product,
    SUM(CASE WHEN month = 'Jan' THEN revenue END) AS jan_rev,
    SUM(CASE WHEN month = 'Feb' THEN revenue END) AS feb_rev,
    SUM(CASE WHEN month = 'Mar' THEN revenue END) AS mar_rev
FROM monthly_revenue
GROUP BY product;


-- === UNPIVOT: columns → rows ===

-- Spark SQL (UNPIVOT available in 3.4+)
SELECT product, month, revenue
FROM quarterly_report
UNPIVOT (revenue FOR month IN (q1_rev, q2_rev, q3_rev, q4_rev));

-- DuckDB
UNPIVOT quarterly_report
ON q1_rev, q2_rev, q3_rev, q4_rev
INTO NAME month VALUE revenue;

-- Athena (Trino) — use CROSS JOIN UNNEST or UNION ALL
SELECT product, month, revenue
FROM quarterly_report
CROSS JOIN UNNEST(
    ARRAY['Q1', 'Q2', 'Q3', 'Q4'],
    ARRAY[q1_rev, q2_rev, q3_rev, q4_rev]
) AS t(month, revenue);

-- Manual unpivot (any dialect — UNION ALL)
SELECT product, 'Q1' AS quarter, q1_rev AS revenue FROM quarterly_report
UNION ALL
SELECT product, 'Q2', q2_rev FROM quarterly_report
UNION ALL
SELECT product, 'Q3', q3_rev FROM quarterly_report
UNION ALL
SELECT product, 'Q4', q4_rev FROM quarterly_report;
```

## Configuration

| Dialect | PIVOT | UNPIVOT | Dynamic PIVOT |
|---------|-------|---------|--------------|
| Spark SQL | Native (3.4+) | Native (3.4+) | Via DataFrame API |
| Athena (Trino) | CASE WHEN | CROSS JOIN UNNEST | Via prepared statement |
| DuckDB | Native (PIVOT ON) | Native (UNPIVOT ON) | Via prepared statement |
| Iceberg SQL | Via engine | Via engine | Via engine |
| PostgreSQL | `crosstab()` extension | UNNEST | Via `crosstab()` |

## Example Usage

```sql
-- Dynamic pivot in Spark SQL (when values aren't known ahead of time)
-- Use DataFrame API:
-- df.groupBy("product").pivot("month").agg(sum("revenue"))

-- DuckDB dynamic pivot with prepared statement:
-- PIVOT monthly_revenue ON month USING SUM(revenue) GROUP BY product;
-- (DuckDB auto-discovers distinct values when IN clause is omitted)
```

## See Also

- [cross-dialect](../patterns/cross-dialect.md)
- [set-operations](../concepts/set-operations.md)
