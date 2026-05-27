# Iceberg Format Spec

> **Purpose**: Apache Iceberg v3 — metadata architecture, partition evolution, deletion vectors, variant type, geospatial types, row lineage
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Apache Iceberg is an open table format that brings ACID transactions, schema evolution, and partition evolution to data lakes. Version 3 introduces binary deletion vectors (faster merge-on-read), the Variant type for semi-structured data, Geometry/Geography types for geospatial workloads, nanosecond timestamps, default column values, and row lineage tracking. Hidden partitioning decouples physical layout from query predicates — users filter on `event_timestamp`, the engine translates to `days(event_timestamp)` partitioning.

## Metadata Architecture

| Layer | Purpose |
|-------|---------|
| Catalog | Tracks current metadata pointer (REST, Glue, Hive) |
| Metadata file | Schema, partition spec, properties, snapshot log |
| Manifest list | Points to manifest files per snapshot |
| Manifest file | Lists data files with column-level stats (min/max/null counts) |
| Data file | Actual Parquet/ORC/Avro files on object storage |

Reads never touch the catalog after resolving the current metadata pointer — all planning uses manifest-level statistics for partition pruning and predicate pushdown.

## Version Comparison

| Feature | Iceberg v2 | Iceberg v3 |
|---------|-----------|-----------|
| Row-level deletes | Position + equality deletes | **Binary deletion vectors** (bitmap-based, faster) |
| Delete mode | copy-on-write or merge-on-read | merge-on-read with deletion vectors |
| Partition evolution | Yes | Yes (improved metadata) |
| Hidden partitioning | Yes | Yes + **multi-argument transforms** |
| Schema evolution | Full | Full + **default column values** |
| New types | — | **Variant** (semi-structured), **Geometry/Geography** (geospatial), nanosecond timestamps |
| Row lineage | No | **Yes** (track row origin across writes) |
| REST Catalog | Community spec | Apache standard (Polaris TLP) |
| Engine support | Spark, Trino | Spark, Trino, DuckDB, Athena, Dremio, StarRocks |

## Hidden Partitioning

```sql
-- Users filter on event_timestamp, engine handles layout
CREATE TABLE catalog.analytics.events (
    event_timestamp TIMESTAMP,
    user_id         STRING,
    payload         STRING
)
USING iceberg
PARTITIONED BY (days(event_timestamp), bucket(16, user_id))
TBLPROPERTIES ('format-version' = '3');

-- Queries auto-prune partitions via metadata
SELECT * FROM catalog.analytics.events
WHERE event_timestamp > '2026-01-01';
```

## Partition Evolution

```sql
-- Change strategy without rewriting existing data
ALTER TABLE catalog.analytics.events
  DROP PARTITION FIELD days(event_timestamp);
ALTER TABLE catalog.analytics.events
  ADD PARTITION FIELD hours(event_timestamp);
-- Old data stays in day partitions; new data writes to hour partitions
-- Queries span both seamlessly via metadata
```

## v3 Deletion Vectors

```sql
-- Row-level delete uses binary deletion vectors (bitmap per data file)
DELETE FROM catalog.analytics.events
WHERE user_id = 'user-to-forget' AND event_timestamp < '2025-01-01';
```

Deletion vectors store a compact bitmap of deleted row positions per data file. Reads merge the bitmap at scan time (merge-on-read), avoiding full file rewrites on every delete. Compaction later applies the deletes physically.

## Iceberg v4 (Proposed)

| Proposal | Purpose |
|----------|---------|
| Content-addressable metadata | Deduplicate metadata files, reduce storage |
| Streaming-friendly commits | Lower commit latency for real-time ingestion |
| Improved statistics | Better min/max/NDV stats for query planning |
| Relative file paths | Simplified table relocation and migration |
| Metadata compression | Reduce metadata overhead for large tables |

## Common Mistakes

### Wrong

```sql
-- Explicit partitioning exposes layout to users
CREATE TABLE events (
    event_date DATE,
    ...
) PARTITIONED BY (event_date);
```

### Correct

```sql
-- Hidden partitioning: users filter on event_timestamp, engine handles layout
CREATE TABLE events (
    event_timestamp TIMESTAMP,
    ...
) USING iceberg
PARTITIONED BY (days(event_timestamp));
```

## Related

- [glue-catalog concept](glue-catalog.md)
- [ddl-operations pattern](../patterns/ddl-operations.md)
- [merge-operations pattern](../patterns/merge-operations.md)
- [time-travel pattern](../patterns/time-travel.md)
