# Iceberg Time Travel

> **Purpose**: Snapshot queries, VERSION AS OF, TIMESTAMP AS OF, rollback, snapshot management
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Iceberg maintains a snapshot log of every committed write. Time travel queries read historical states of a table without restoring or copying data — the engine reads the manifest list for the target snapshot and resolves the corresponding data files.

## The Pattern

### Query by Snapshot ID

```sql
-- Find available snapshots
SELECT * FROM DataLakeCatalog.analytics.fleet_positions.snapshots;

-- Query a specific snapshot
SELECT * FROM DataLakeCatalog.analytics.fleet_positions
VERSION AS OF 12345678901234;
```

### Query by Timestamp

```sql
-- Query the table as it was at a specific point in time
SELECT * FROM DataLakeCatalog.analytics.fleet_positions
TIMESTAMP AS OF '2026-04-15 14:30:00';

-- Useful for auditing: "what did this table look like yesterday?"
SELECT COUNT(*) AS row_count
FROM DataLakeCatalog.analytics.fleet_positions
TIMESTAMP AS OF '2026-04-14';
```

### Rollback to Previous State

```sql
-- Rollback to a specific snapshot (discards later snapshots)
CALL catalog.system.rollback_to_snapshot(
    table       => 'DataLakeCatalog.analytics.fleet_positions',
    snapshot_id => 12345678901234
);

-- Rollback to a timestamp
CALL catalog.system.rollback_to_timestamp(
    table     => 'DataLakeCatalog.analytics.fleet_positions',
    timestamp => TIMESTAMP '2026-04-15 14:30:00'
);
```

### Incremental Read (Changes Between Snapshots)

```sql
-- Read only the rows that changed between two snapshots
SELECT * FROM DataLakeCatalog.analytics.fleet_positions
WHERE _change_type IN ('insert', 'delete')
  AND _commit_snapshot_id BETWEEN 1234 AND 5678;
```

In PySpark:

```python
df = (
    spark.read.format("iceberg")
    .option("start-snapshot-id", "1234")
    .option("end-snapshot-id", "5678")
    .load("DataLakeCatalog.analytics.fleet_positions")
)
```

## Quick Reference

| Operation | Syntax | Use Case |
|-----------|--------|----------|
| Query by snapshot | `VERSION AS OF {id}` | Reproducible reads |
| Query by time | `TIMESTAMP AS OF '{ts}'` | Audit, debugging |
| Rollback to snapshot | `rollback_to_snapshot()` | Undo bad writes |
| Rollback to time | `rollback_to_timestamp()` | Undo bad writes |
| Incremental read | `start-snapshot-id` / `end-snapshot-id` | CDC, change feeds |
| List snapshots | `SELECT * FROM table.snapshots` | Explore history |
| List history | `SELECT * FROM table.history` | Metadata audit |

## Common Mistakes

### Wrong

```text
Relying on time travel for long-term backup.
Snapshot expiration (table-maintenance) deletes old snapshots —
time travel only works within the retention window.
```

### Correct

```text
Use time travel for short-term debugging and auditing (7-30 day window).
For long-term backup, use Iceberg table snapshots or S3 versioning.
Set expire_snapshots retain_last and older_than to match your audit needs.
```

## Related

- [format-spec concept](../concepts/format-spec.md)
- [table-maintenance pattern](table-maintenance.md)
- [merge-operations pattern](merge-operations.md)
