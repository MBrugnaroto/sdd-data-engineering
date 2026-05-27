# SQL Patterns Quick Reference

> Fast lookup tables. For code examples, see linked files.
> MCP Validated: 2026-03-26 | Updated with DuckDB 1.3+, ASOF JOIN, time_bucket, lambda syntax changes

## Window Function Syntax by Dialect

| Function | Spark SQL | Athena (Trino) | DuckDB | Iceberg SQL |
|----------|-----------|----------------|--------|-------------|
| `ROW_NUMBER()` | Yes | Yes | Yes | Yes (via engine) |
| `QUALIFY` | No | No | Yes | No |
| `NTILE(n)` | Yes | Yes | Yes | Yes (via engine) |
| `FIRST_VALUE` | Yes | Yes | Yes | Yes (via engine) |
| `NTH_VALUE` | Yes | Yes | Yes | Yes (via engine) |

## CTE Support Matrix

| Feature | Spark SQL | Athena (Trino) | DuckDB | Postgres | Iceberg SQL |
|---------|-----------|----------------|--------|----------|-------------|
| Standard CTE | Yes | Yes | Yes | Yes | Yes (via engine) |
| Recursive CTE | Limited (3.4+) | Yes | Yes | Yes | Via engine |
| Materialized CTE | No | No | No | Yes | No |
| CTE in DML | Limited | Yes | Yes | Yes | Via engine |

## QUALIFY Clause (Filter Window Results)

| Dialect | Support | Alternative |
|---------|---------|-------------|
| DuckDB | Native | -- |
| Spark SQL (OSS) | No | Subquery + WHERE |
| Athena (Trino) | No | Subquery + WHERE |
| Postgres | No | Subquery + WHERE |

## Cross-Dialect Type Mapping

| Concept | Spark SQL | Athena (Trino) | DuckDB | Postgres |
|---------|-----------|----------------|--------|----------|
| Array | `ARRAY` | `ARRAY` | `T[]` | `T[]` |
| Struct | `STRUCT` | `ROW` | `STRUCT` | Composite type |
| JSON | `STRING` (JSON) | `JSON` | `JSON` | `jsonb` |
| Flatten | `explode()` | `UNNEST()` | `unnest()` | `unnest()` |
| Date trunc | `DATE_TRUNC('month', d)` | `DATE_TRUNC('month', d)` | `DATE_TRUNC('month', d)` | `DATE_TRUNC('month', d)` |

## ASOF JOIN (DuckDB)

| Dialect | Syntax | Notes |
|---------|--------|-------|
| DuckDB | `FROM t1 ASOF JOIN t2 ON t1.id = t2.id AND t1.ts >= t2.ts` | Efficient temporal lookup |
| Others | Subquery + `ROW_NUMBER()` or `LATERAL JOIN` | Manual workaround |

## time_bucket (Time-Series Bucketing)

| Dialect | Syntax | Example |
|---------|--------|---------|
| DuckDB | `time_bucket(INTERVAL '15 min', ts)` | Align sensor data to 15-min intervals |
| TimescaleDB | `time_bucket('15 minutes', ts)` | Same concept, different syntax |
| Spark SQL | `WINDOW(ts, '15 minutes')` | Structured streaming; for batch use `DATE_TRUNC` |
| Athena (Trino) | `DATE_TRUNC('minute', ts) - (MINUTE(ts) % 15) * INTERVAL '1' MINUTE` | Manual bucketing |

## DuckDB 1.3+ Changes

| Change | Details |
|--------|---------|
| Lambda syntax | `x -> x + 1` deprecated; use `(x) -> x + 1` (double arrow planned) |
| ASOF JOIN pipeline | Improved performance for large temporal joins |
| glibc requirement | Official binaries require glibc 2.28+ |
| `COLUMNS()` regex | `SELECT COLUMNS('revenue_.*') FROM tbl` for dynamic column selection |
| List comprehension | `[x * 2 FOR x IN [1,2,3] IF x > 1]` |

## Anti-Pattern Checklist

| Anti-Pattern | Fix |
|-------------|-----|
| `SELECT *` | Explicit column list |
| `DISTINCT` masking duplication | Fix upstream JOIN |
| Correlated subquery | Rewrite as JOIN or window |
| Implicit type cast | Explicit `CAST(col AS type)` |
| `ORDER BY` without `LIMIT` | Add LIMIT or remove ORDER BY |
| `NOT IN (subquery with NULLs)` | Use `NOT EXISTS` instead |
