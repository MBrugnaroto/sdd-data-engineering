# Audit Columns (`dl_applied_by`, `dl_created_at`, `dl_updated_at`)

> **Purpose**: The three mandatory audit columns that every Iceberg table in the Localiza data lake must carry — their types, how to populate them, and how they behave under Iceberg `MERGE INTO`.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-20

## Overview

Every final table written to the Localiza data lake (any layer — `raw`, `context`, or `semantic`) carries three audit columns prefixed with `dl_` (*data lake*). They answer "**who** wrote this row, **when** did it first land, and **when** was it last touched". They are required by the contracts validator ([.cursor/skills/data-contracts-builder/scripts/validate.py](../../../skills/data-contracts-builder/scripts/validate.py)), enforced by the test helper `assert_audit_columns_present` ([.cursor/skills/spark-iceberg-fixtures/SKILL.md](../../../skills/spark-iceberg-fixtures/SKILL.md)), and written into every DDL template by the `etl-scaffolding` skill.

## The Concept

```sql
CREATE TABLE m7_dl_context_ll.vehicle_telemetry_daily (
  id            int,
  event_date    date,
  -- ... business columns ...
  dl_applied_by string,     -- who wrote this row (job / script / lambda name)
  dl_created_at timestamp,  -- when it was first inserted (never updated on MERGE)
  dl_updated_at timestamp   -- when it was last touched (insert OR update)
)
PARTITIONED BY (day(event_date))
TBLPROPERTIES ('table_type'='ICEBERG', 'format'='parquet');
```

## Quick Reference

| Column | Type | Source of value | Mutability |
|--------|------|-----------------|------------|
| `dl_applied_by` | `string` | `config.applied_by` (Glue/EMR: `sys.argv[0].split("/")[-1]`; Lambda: `AWS_LAMBDA_FUNCTION_NAME`) | Updated to latest writer on MERGE update |
| `dl_created_at` | `timestamp` (UTC) | `current_timestamp()` at **insert** time | **Immutable** — set only on first insert |
| `dl_updated_at` | `timestamp` (UTC) | `current_timestamp()` at every write | Updated to `current_timestamp()` on MERGE update |

## How to Populate

### PySpark / Iceberg

```python
from pyspark.sql.functions import current_timestamp, lit

final_df = (
    business_df
    .withColumn("dl_applied_by", lit(config.applied_by))
    .withColumn("dl_created_at", current_timestamp())
    .withColumn("dl_updated_at", current_timestamp())
)

final_df.writeTo("DataLakeCatalog.m7_dl_context_ll.vehicle_telemetry_daily").append()
```

All three columns are added in the **transform stage** (see the `Transformation` class in the `etl-scaffolding` templates). For append-only writes, `dl_created_at` and `dl_updated_at` receive the same value.

### Lambda / Glue Python Shell (Polars → Parquet)

```python
import polars as pl
from datetime import datetime, timezone

now = datetime.now(timezone.utc)
final_df = business_df.with_columns(
    pl.lit(config.applied_by).alias("dl_applied_by"),
    pl.lit(now).alias("dl_created_at"),
    pl.lit(now).alias("dl_updated_at"),
)
```

## Behavior Under Iceberg `MERGE INTO`

The three columns behave differently in a MERGE — this is the single most-missed rule.

```sql
MERGE INTO target t
USING source_view s
ON t.id = s.id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

| Column | On `WHEN NOT MATCHED … INSERT` | On `WHEN MATCHED … UPDATE SET *` |
|--------|-------------------------------|----------------------------------|
| `dl_applied_by` | From source view | **Overwritten** from source view → latest writer |
| `dl_created_at` | From source view (= `current_timestamp()` at insert) | **Overwritten** from source view ⚠️ — see rule below |
| `dl_updated_at` | From source view | **Overwritten** from source view → new `current_timestamp()` |

Because `UPDATE SET *` copies **every** column from the source view, you must shape the source view carefully:

- `dl_updated_at` in the source view → `current_timestamp()` (always).
- `dl_applied_by` in the source view → `config.applied_by` (always).
- `dl_created_at` in the source view → **the existing target value** for matched rows, and `current_timestamp()` for new rows. Otherwise you'll silently rewrite the insert timestamp every time a row is updated.

### Correct Source View for MERGE (preserves `dl_created_at`)

```python
source_view = (
    incoming_df.alias("s")
    .join(target_df.select("id", "dl_created_at").alias("t"), on="id", how="left")
    .select(
        "s.*",
        F.coalesce(F.col("t.dl_created_at"), F.current_timestamp()).alias("dl_created_at"),
        F.current_timestamp().alias("dl_updated_at"),
        F.lit(config.applied_by).alias("dl_applied_by"),
    )
)
source_view.createOrReplaceTempView("source_view")
spark.sql("MERGE INTO target t USING source_view s ON t.id = s.id WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
```

Alternative: use explicit column lists (`UPDATE SET col1 = s.col1, …`) and **omit** `dl_created_at` from the `UPDATE SET` clause so it stays untouched on matched rows.

## Common Mistakes

### Wrong — `dl_updated_at` computed once outside Spark

```python
now = datetime.now()  # Python time, no timezone, evaluated on the driver
final_df = df.withColumn("dl_updated_at", lit(now))
```

Uses driver wall clock (may drift, no UTC guarantee) and, for MERGE, all rows share an identical literal — fine for a single batch but surprising if the source view is reused.

### Correct — `current_timestamp()` (executor-side, UTC)

```python
final_df = df.withColumn("dl_updated_at", current_timestamp())
```

### Wrong — Forgetting `dl_created_at` preservation in MERGE

```python
source_view = incoming.withColumn("dl_created_at", current_timestamp())  # rewrites history on every update
```

### Correct — Coalesce against target

```python
source_view = incoming.join(target.select("id", "dl_created_at"), "id", "left") \
    .withColumn("dl_created_at", F.coalesce("dl_created_at", F.current_timestamp()))
```

## Related

- [concepts/layer-naming.md](layer-naming.md) — the `{layer}` that plugs into the database name holding the table
- [concepts/env-and-naming.md](env-and-naming.md) — `database_name` / `table_name` conventions
- [patterns/logging-and-exceptions.md](../patterns/logging-and-exceptions.md) — how failures in the transform stage surface
- [../../lakehouse/iceberg/patterns/merge-operations.md](../../lakehouse/iceberg/patterns/merge-operations.md) — generic Iceberg MERGE reference (not Localiza-specific)
