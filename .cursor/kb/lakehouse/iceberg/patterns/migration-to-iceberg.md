# Migration to Iceberg

> **Purpose**: Hive→Iceberg, Parquet→Iceberg migration, in-place metadata-only migration, dual-write validation
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Migrating from legacy formats (Hive, raw Parquet) to Iceberg. Iceberg supports in-place migration (metadata-only, no data rewrite) via the `migrate()` and `add_files()` procedures. Validation ensures data integrity post-migration.

## The Pattern

### Strategy 1: Hive → Iceberg (In-Place Migration)

No data rewrite — adds Iceberg metadata on top of existing Parquet files.

```sql
-- Migrate Hive table to Iceberg (metadata-only)
CALL catalog.system.migrate('hive_catalog.analytics.orders');

-- Verify: table is now Iceberg with original data intact
SELECT COUNT(*) FROM catalog.analytics.orders;
DESCRIBE EXTENDED catalog.analytics.orders;
-- Should show: Provider = iceberg

-- Add Iceberg features post-migration
ALTER TABLE catalog.analytics.orders ADD PARTITION FIELD days(order_date);
ALTER TABLE catalog.analytics.orders SET TBLPROPERTIES (
    'format-version' = '3',
    'write.delete.mode' = 'merge-on-read'
);
```

### Strategy 2: Parquet → Iceberg (add_files)

No data rewrite — registers existing Parquet files in Iceberg metadata.

```sql
CALL catalog.system.add_files(
    table        => 'catalog.bronze.orders',
    source_table => '`s3://data-lake/raw/orders/`'
);
```

### Strategy 3: Dual-Write + Cutover (Large Tables)

For tables that cannot tolerate any downtime, write to both old and new formats in parallel, then cut over.

```text
1. Create Iceberg table with same schema
2. Backfill historical data (CTAS or INSERT INTO ... SELECT)
3. Enable dual-write in the pipeline
4. Validate row counts and checksums match
5. Cut over reads to Iceberg
6. Disable writes to old format
```

## Validation

### Row Count Validation

```sql
SELECT 'source' AS dataset, COUNT(*) AS row_count
FROM hive_catalog.analytics.orders
UNION ALL
SELECT 'target' AS dataset, COUNT(*) AS row_count
FROM catalog.analytics.orders;
```

### Checksum Validation

```sql
SELECT
    'source' AS dataset,
    COUNT(*) AS rows,
    SUM(HASH(order_id)) AS id_checksum,
    SUM(total_amount) AS amount_sum,
    COUNT(DISTINCT customer_id) AS unique_customers
FROM hive_catalog.analytics.orders
UNION ALL
SELECT
    'target' AS dataset,
    COUNT(*) AS rows,
    SUM(HASH(order_id)) AS id_checksum,
    SUM(total_amount) AS amount_sum,
    COUNT(DISTINCT customer_id) AS unique_customers
FROM catalog.analytics.orders;
```

### Diff Query

```sql
SELECT * FROM hive_catalog.analytics.orders
EXCEPT
SELECT * FROM catalog.analytics.orders;
```

## Quick Reference

| Migration Path | Method | Data Rewrite? | Downtime |
|---------------|--------|--------------|----------|
| Hive → Iceberg | `migrate()` | No (metadata only) | Seconds |
| Parquet → Iceberg | `add_files()` | No (metadata only) | Seconds |
| Any → Iceberg (large) | Dual-write + cutover | Yes (parallel writes) | Zero (blue-green) |

## Common Mistakes

### Wrong

```text
Running migrate() on a table with active writers — risk of data loss.
Skipping validation after migration.
```

### Correct

```text
Pause writes before running migrate(). Validate row counts and checksums.
After migration, run compaction to optimize file sizes for Iceberg reads.
```

## Related

- [ddl-operations pattern](ddl-operations.md)
- [table-maintenance pattern](table-maintenance.md)
- [format-spec concept](../concepts/format-spec.md)
