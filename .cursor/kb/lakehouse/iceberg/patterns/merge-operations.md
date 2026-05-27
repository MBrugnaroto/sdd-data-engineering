# Iceberg Merge Operations

> **Purpose**: MERGE INTO, INSERT OVERWRITE, three write strategies (insert_current, insert_history, upsert), audit column pattern
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Core write operations for Iceberg tables: full overwrite, partition-level overwrite, and upsert via MERGE INTO. The ETL template provides three standard strategies as `Load` class methods, each suited to different table types. All writes include audit columns for lineage tracking.

## Write Strategies

### 1. insert_current — Full Table Overwrite

Use for dimension tables or small tables that are always fully recomputed.

```sql
INSERT OVERWRITE DataLakeCatalog.{database_name}.{table_name}
SELECT * FROM vw_transformed_data
```

```python
@dataclass
class Load:
    ctx: ETLContext
    config: ETLConfig

    def insert_current(self) -> None:
        SQL = f"""
            INSERT OVERWRITE DataLakeCatalog.{self.config.database_name}.{self.config.table_name}
            SELECT * FROM vw_simple_positions
        """
        self.ctx.spark.sql(SQL)
```

### 2. insert_history — Partition-Level Overwrite

Use for fact/event tables partitioned by date where only the current partition should be replaced. Requires partition columns (`year`, `month`, `day`) added by Transform.

```sql
INSERT OVERWRITE DataLakeCatalog.{database_name}.{table_name}_history
SELECT * FROM vw_transformed_history
```

```python
def insert_history(self) -> None:
    SQL = f"""
        INSERT OVERWRITE DataLakeCatalog.{self.config.database_name}.{self.config.table_name}_history
        SELECT * FROM vw_simple_positions_history
    """
    self.ctx.spark.sql(SQL)
```

### 3. upsert — MERGE INTO

Use for slowly changing dimensions or tables that receive both new and updated records. Matches on primary key columns defined in `ETLConfig`.

```sql
MERGE INTO DataLakeCatalog.{database_name}.{table_name} curr
USING vw_transformed_data new
    ON new.pk_col1 = curr.pk_col1 AND new.pk_col2 = curr.pk_col2
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
```

```python
def upsert(self) -> None:
    if not self.config.primary_key:
        raise ValueError("primary_key must be defined in ETLConfig for upsert")

    target = f"DataLakeCatalog.{self.config.database_name}.{self.config.table_name}"
    merge_cond = " AND ".join(
        [f"new.{key} = curr.{key}" for key in self.config.primary_key]
    )
    SQL = f"""
        MERGE INTO {target} curr
        USING vw_simple_positions new
            ON {merge_cond}
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """
    self.ctx.spark.sql(SQL)
```

## Audit Column Pattern

Transform always adds these columns before Load:

```sql
SELECT
    -- Business columns
    vehicleid AS vehicle_id,
    positiondate AS position_date,
    latitude,
    longitude,
    -- Audit columns (required for lineage)
    '{applied_by}' AS dl_applied_by,
    current_timestamp() AS dl_created_at,
    current_timestamp() AS dl_updated_at
FROM vw_source_data
```

The `dl_applied_by` value comes from `ETLConfig.applied_by`, which defaults to the pipeline script filename.

## Strategy Selection Guide

| Scenario | Strategy | Table Type |
|----------|----------|------------|
| Small dimension, full recompute | `insert_current` | Dimensions |
| Daily fact table, partition replace | `insert_history` | Facts/events |
| SCD Type 1, incremental updates | `upsert` | Slowly changing dims |
| Append-only event stream | `INSERT INTO` (no overwrite) | Event logs |

## Quick Reference

| Operation | SQL | Mode |
|-----------|-----|------|
| Full overwrite | `INSERT OVERWRITE ... SELECT *` | Replaces all data |
| Partition overwrite | `INSERT OVERWRITE` + dynamic partition | Replaces matching partitions |
| Upsert | `MERGE INTO ... WHEN MATCHED/NOT MATCHED` | Insert + update |
| Append | `INSERT INTO ... SELECT *` | Adds rows |

## Common Mistakes

### Wrong

```python
# Spark SQL + Iceberg does not support UPDATE SET *, col = expr
MERGE INTO target
USING source ON ...
WHEN MATCHED THEN UPDATE SET *, dl_updated_at = current_timestamp()
```

### Correct

```python
# Set dl_updated_at in the source view (Transform stage) before MERGE
# Then use UPDATE SET * which copies all columns including the updated timestamp
```

## Related

- [ddl-operations pattern](ddl-operations.md)
- [time-travel pattern](time-travel.md)
- [table-maintenance pattern](table-maintenance.md)
- [format-spec concept](../concepts/format-spec.md)
