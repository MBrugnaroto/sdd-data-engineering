# Iceberg DDL Operations

> **Purpose**: CREATE TABLE, TBLPROPERTIES conventions, hidden partitioning best practices, LOCATION patterns, partition evolution
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Iceberg DDL for table creation, property configuration, and partition management. Tables use hidden partitioning to decouple physical layout from user queries and include standard audit columns for lineage tracking.

## The Pattern

### Table Creation with Hidden Partitioning

```sql
CREATE TABLE IF NOT EXISTS DataLakeCatalog.analytics_silver.fleet_positions (
    vehicle_id      INT          NOT NULL,
    position_date   DATE         NOT NULL,
    latitude        DOUBLE,
    longitude       DOUBLE,
    dl_applied_by   STRING       NOT NULL,
    dl_created_at   TIMESTAMP    NOT NULL,
    dl_updated_at   TIMESTAMP    NOT NULL
)
PARTITIONED BY (day(position_date))
LOCATION 's3://m7-us-east-1-silver-layer-hml/fleet/fleet_positions'
TBLPROPERTIES (
    'table_type'              = 'ICEBERG',
    'format'                  = 'parquet',
    'format-version'          = '3',
    'write_compression'       = 'zstd',
    'write.delete.mode'       = 'merge-on-read',
    'write.update.mode'       = 'merge-on-read',
    'write.merge.mode'        = 'merge-on-read',
    'commit.retry.num-retries'= '4'
);
```

### Audit Columns Convention

Every Iceberg table includes three standard audit columns:

| Column | Type | Purpose |
|--------|------|---------|
| `dl_applied_by` | STRING | Pipeline script name that produced the row |
| `dl_created_at` | TIMESTAMP | When the row was first written |
| `dl_updated_at` | TIMESTAMP | When the row was last modified |

### TBLPROPERTIES Reference

| Property | Recommended Value | Purpose |
|----------|------------------|---------|
| `format-version` | `3` | Enable deletion vectors, variant type |
| `format` | `parquet` | Data file format |
| `write_compression` | `zstd` | Balance between ratio and speed |
| `write.delete.mode` | `merge-on-read` | Use deletion vectors instead of copy-on-write |
| `write.update.mode` | `merge-on-read` | Faster updates for MERGE operations |
| `commit.retry.num-retries` | `4` | Handle concurrent write conflicts |

### LOCATION Patterns per Environment

```text
s3://m7-us-east-1-{layer}-layer-{env}/{squad}/{table_name}

Examples:
  DEV:  s3://m7-us-east-1-silver-layer-dev/fleet/fleet_positions
  HML:  s3://m7-us-east-1-silver-layer-hml/fleet/fleet_positions
  PROD: s3://m7-us-east-1-silver-layer-prod/fleet/fleet_positions
```

The `output_bucket` in `ETLConfig` derives this automatically:

```python
layer_map = {"bronze": "raw-layer", "silver": "silver-layer", "gold": "gold-layer"}
output_bucket = f"m7-us-east-1-{layer_map[layer]}-{env}"
```

### Partition Evolution

```sql
-- Change from day to hour partitioning (no data rewrite)
ALTER TABLE DataLakeCatalog.analytics_silver.fleet_positions
  DROP PARTITION FIELD day(position_date);
ALTER TABLE DataLakeCatalog.analytics_silver.fleet_positions
  ADD PARTITION FIELD hours(position_date);
```

### Hidden Partitioning Transforms

| Transform | Example | Use Case |
|-----------|---------|----------|
| `year(ts)` | Yearly partitions | Low-volume tables |
| `month(ts)` | Monthly partitions | Medium-volume tables |
| `day(ts)` | Daily partitions | High-volume fact tables |
| `hours(ts)` | Hourly partitions | Real-time/streaming |
| `bucket(N, col)` | Hash partitions | High-cardinality keys |
| `truncate(N, col)` | Prefix partitions | String-based keys |

## Common Mistakes

### Wrong

```sql
-- Explicit partition columns force users to know physical layout
CREATE TABLE events (
    event_date DATE,
    year STRING,
    month STRING,
    day STRING
) PARTITIONED BY (year, month, day);
```

### Correct

```sql
-- Hidden partitioning: engine handles layout, users query naturally
CREATE TABLE events (
    event_date DATE
) USING iceberg
PARTITIONED BY (day(event_date));
```

## Related

- [format-spec concept](../concepts/format-spec.md)
- [merge-operations pattern](merge-operations.md)
- [schema-evolution pattern](schema-evolution.md)
- [glue-catalog concept](../concepts/glue-catalog.md)
