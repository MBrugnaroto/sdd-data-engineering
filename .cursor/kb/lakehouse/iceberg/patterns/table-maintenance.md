# Iceberg Table Maintenance

> **Purpose**: Compaction (rewrite_data_files), snapshot expiration, orphan file removal, manifest rewrite, position delete rewrite, scheduling
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Iceberg tables accumulate small files, expired snapshots, and orphan data over time. Regular maintenance keeps query performance high and storage costs low. The five core procedures are: data file compaction, snapshot expiration, orphan file removal, manifest rewrite, and position delete file rewrite.

## The Pattern

### Compaction (rewrite_data_files)

Merges small files into larger, sorted files for optimal scan performance.

```sql
CALL catalog.system.rewrite_data_files(
    table   => 'DataLakeCatalog.analytics.fleet_positions',
    strategy => 'sort',
    sort_order => 'vehicle_id DESC, position_date ASC'
);
```

Configuration parameters for the sort strategy:

| Parameter | Recommended | Purpose |
|-----------|-------------|---------|
| `target-file-size-bytes` | 32 MB (33554432) | Target output file size |
| `min-file-size-bytes` | 16 MB (16777216) | Skip files above this size |
| `max-file-size-bytes` | 50 MB (52428800) | Upper bound for output files |

### Snapshot Expiration

Removes metadata for old snapshots. Data files still referenced by newer snapshots are preserved.

```sql
CALL catalog.system.expire_snapshots(
    table       => 'DataLakeCatalog.analytics.fleet_positions',
    older_than  => TIMESTAMP '2026-04-09',  -- keep 7 days
    retain_last => 10
);
```

### Orphan File Removal

Deletes data files on S3 that are no longer referenced by any snapshot metadata.

```sql
CALL catalog.system.remove_orphan_files(
    table      => 'DataLakeCatalog.analytics.fleet_positions',
    older_than => TIMESTAMP '2026-04-09'
);
```

### Manifest Rewrite

Consolidates manifest files to reduce metadata overhead and speed up query planning.

```sql
CALL catalog.system.rewrite_manifests(
    table => 'DataLakeCatalog.analytics.fleet_positions'
);
```

### Position Delete File Rewrite

Applies pending position deletes into data files, converting merge-on-read to copy-on-write for affected rows.

```sql
CALL catalog.system.rewrite_position_delete_files(
    table => 'DataLakeCatalog.analytics.fleet_positions'
);
```

## Programmatic Maintenance (Reference Pattern)

The atlas library provides `MaintenanceProcedureHandler` for declarative maintenance configuration:

```python
from atlas.spark.iceberg import (
    MaintenanceProcedureHandler, Orchestrator,
    Frequency, RewriteStrategy,
)

plan = MaintenanceProcedureHandler(
    catalog="DataLakeCatalog",
    table_name=f'{config.database_name}.{config.table_name}',
    run_expire_snapshots_frequency=Frequency.WEEKLY,
    run_rewrite_data_files_frequency=Frequency.WEEKLY,
    run_orphan_cleanup_frequency=Frequency.WEEKLY,
    run_rewrite_manifest_frequency=Frequency.WEEKLY,
    run_rewrite_pos_del_files_frequency=Frequency.WEEKLY,
    rewrite_data_strategy=RewriteStrategy.SORT,
    rewrite_data_sort_order='vehicle_id DESC, position_date ASC',
    rewrite_data_max_file_size_mb=50,
    rewrite_data_min_file_size_mb=16,
    rewrite_data_target_file_size_mb=32,
).get_execution_plan()

Orchestrator(spark).execute_maintenance(plan)
```

This runs at the end of the ETL pipeline after all date iterations complete.

## Scheduling Recommendations

| Procedure | Frequency | Notes |
|-----------|-----------|-------|
| `rewrite_data_files` | Daily or weekly | Run when small file ratio > 50% per partition |
| `expire_snapshots` | Daily | Retain 7-30 days depending on audit needs |
| `remove_orphan_files` | Weekly | Conservative — wait for snapshot expiration first |
| `rewrite_manifests` | Monthly | After large schema changes or bulk loads |
| `rewrite_position_delete_files` | Weekly | When merge-on-read deletes accumulate |

## Common Mistakes

| Don't | Do |
|-------|-----|
| Skip compaction schedule | `rewrite_data_files` weekly minimum |
| Unlimited snapshot retention | Set retention period (7-30 days) |
| Ignore small files | Monitor file count, compact when >1000 per partition |
| Run orphan removal before snapshot expiration | Expire snapshots first, then clean orphans |
| Compact during peak query hours | Schedule maintenance in off-peak windows |

## Related

- [ddl-operations pattern](ddl-operations.md)
- [merge-operations pattern](merge-operations.md)
- [format-spec concept](../concepts/format-spec.md)
