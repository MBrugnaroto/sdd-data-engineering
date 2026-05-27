# Schema Evolution

> **Purpose**: Handling schema changes across Medallion layers with Iceberg evolution features and numbered migrations
> **MCP Validated**: 2026-04-16

## When to Use

- Source systems add new columns that need to propagate through layers
- Data types change or need widening (e.g., INT to BIGINT)
- Columns are renamed or removed in upstream sources
- Migrating from one schema version to another without downtime

## Implementation

Iceberg supports full schema evolution natively — add, rename, drop columns, and widen types — all through metadata-only operations (no data rewrite required).

```python
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, current_timestamp

spark = SparkSession.builder.getOrCreate()


def bronze_schema_evolution(source_path: str, bronze_table: str):
    """Bronze: Accept any schema changes from source automatically."""
    raw_df = spark.read.option("mergeSchema", "true").json(source_path)

    (
        raw_df
        .withColumn("_ingested_at", current_timestamp())
        .writeTo(bronze_table)
        .append()
    )


def silver_schema_migration(silver_table: str, migrations: list[dict]):
    """Apply explicit schema migrations to Silver Iceberg tables."""
    for migration in migrations:
        action = migration["action"]

        if action == "add_column":
            spark.sql(f"""
                ALTER TABLE {silver_table}
                ADD COLUMN {migration['name']} {migration['type']}
            """)

        elif action == "rename_column":
            spark.sql(f"""
                ALTER TABLE {silver_table}
                RENAME COLUMN {migration['old_name']} TO {migration['new_name']}
            """)

        elif action == "change_type":
            spark.sql(f"""
                ALTER TABLE {silver_table}
                ALTER COLUMN {migration['name']} TYPE {migration['new_type']}
            """)

        elif action == "drop_column":
            spark.sql(f"""
                ALTER TABLE {silver_table}
                DROP COLUMN {migration['name']}
            """)


# Usage
migrations = [
    {"action": "add_column", "name": "loyalty_tier", "type": "STRING"},
    {"action": "rename_column", "old_name": "amt", "new_name": "amount"},
    {"action": "change_type", "name": "amount", "new_type": "DECIMAL(12,2)"},
]
silver_schema_migration("silver.sales.cleansed_orders", migrations)
```

## Schema Evolution by Layer

| Capability | Bronze | Silver | Gold |
|-----------|--------|--------|------|
| Auto-add columns | `mergeSchema=true` | Explicit migration | Schema follows Silver |
| Rename columns | Not needed | `ALTER TABLE RENAME COLUMN` | Rebuild from Silver |
| Drop columns | Never | `ALTER TABLE DROP COLUMN` | Rebuild from Silver |
| Type widening | Not needed | `ALTER TABLE ALTER COLUMN TYPE` | Rebuild from Silver |
| Full schema replace | Never | Rare, explicit | `CREATE OR REPLACE TABLE ... AS SELECT` |
| Variant type (semi-structured) | Store as Variant (Iceberg v3) | Extract typed columns from Variant | N/A (use typed columns) |

### Iceberg Schema Evolution SQL

```sql
-- Bronze: auto-evolve schema on write (Iceberg handles via metadata)
ALTER TABLE bronze.sales.raw_events ADD COLUMN new_field STRING;

-- Silver: explicit evolution with full support
ALTER TABLE silver.sales.orders RENAME COLUMN amt TO amount;
ALTER TABLE silver.sales.orders ALTER COLUMN quantity TYPE BIGINT;
ALTER TABLE silver.sales.orders DROP COLUMN deprecated_flag;

-- Gold: rebuild from Silver
CREATE OR REPLACE TABLE gold.sales.agg_revenue AS SELECT ...;
```

## Numbered SQL Migration Pattern

For production pipelines, use numbered migration files applied incrementally:

```text
migrations/
├── 0001-create-fleet-positions.sql
├── 0002-add-speed-column.sql
└── 0003-widen-latitude-precision.sql
```

```sql
-- 0001-create-fleet-positions.sql
CREATE TABLE IF NOT EXISTS DataLakeCatalog.fleet_db.fleet_positions (
    vehicle_id INT,
    position_date DATE,
    latitude DOUBLE,
    longitude DOUBLE,
    dl_applied_by STRING,
    dl_created_at TIMESTAMP,
    dl_updated_at TIMESTAMP
) USING iceberg
LOCATION 's3://m7-us-east-1-silver-layer-{ENV}/data-lake/fleet/fleet_positions';

-- 0002-add-speed-column.sql
ALTER TABLE DataLakeCatalog.fleet_db.fleet_positions ADD COLUMN speed_kmh DOUBLE;

-- 0003-widen-latitude-precision.sql
ALTER TABLE DataLakeCatalog.fleet_db.fleet_positions
    ALTER COLUMN latitude TYPE DECIMAL(11,8);
```

See [Iceberg schema evolution](../../lakehouse/iceberg/patterns/schema-evolution.md) for the `run_schema_evolution()` runner and dev vs non-dev path handling.

## Version Tracking

```sql
CREATE TABLE IF NOT EXISTS meta.schema_versions (
    table_name STRING,
    version INT,
    change_description STRING,
    columns_added ARRAY<STRING>,
    columns_removed ARRAY<STRING>,
    columns_renamed MAP<STRING, STRING>,
    applied_at TIMESTAMP,
    applied_by STRING
) USING iceberg;

INSERT INTO meta.schema_versions VALUES (
    'silver.sales.cleansed_orders', 3,
    'Added loyalty_tier column, renamed amt to amount',
    ARRAY('loyalty_tier'), ARRAY(), MAP('amt', 'amount'),
    current_timestamp(), 'pipeline_v2.1'
);
```

## See Also

- [Bronze Layer](../concepts/bronze-layer.md)
- [Silver Layer](../concepts/silver-layer.md)
- [Incremental Loading](../patterns/incremental-loading.md)
- [Iceberg Schema Evolution](../../lakehouse/iceberg/patterns/schema-evolution.md)
- [Iceberg DDL Operations](../../lakehouse/iceberg/patterns/ddl-operations.md)
