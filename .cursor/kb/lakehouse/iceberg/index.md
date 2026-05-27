# Iceberg Sub-Domain

> **Purpose**: Apache Iceberg table format — format spec, DDL, MERGE, time travel, maintenance, schema evolution, testing, migration
> **MCP Validated**: 2026-04-16

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/format-spec.md](concepts/format-spec.md) | Iceberg v3 format, partition evolution, deletion vectors, variant type |
| [concepts/glue-catalog.md](concepts/glue-catalog.md) | Iceberg + AWS Glue Data Catalog integration and Spark config |

### Patterns (< 200 lines each)

| File | Purpose |
|------|---------|
| [patterns/ddl-operations.md](patterns/ddl-operations.md) | CREATE TABLE, TBLPROPERTIES, hidden partitioning, LOCATION |
| [patterns/merge-operations.md](patterns/merge-operations.md) | MERGE INTO, INSERT OVERWRITE, write strategies (current/history/upsert) |
| [patterns/table-maintenance.md](patterns/table-maintenance.md) | Compaction, snapshot expiration, orphan removal, manifest rewrite |
| [patterns/schema-evolution.md](patterns/schema-evolution.md) | Numbered SQL migrations, incremental application, dev vs deploy paths |
| [patterns/testing-iceberg.md](patterns/testing-iceberg.md) | SparkSession fixtures, multi-catalog conftest, cleanup, integration tests |
| [patterns/time-travel.md](patterns/time-travel.md) | Snapshot queries, VERSION AS OF, TIMESTAMP AS OF, rollback |
| [patterns/migration-to-iceberg.md](patterns/migration-to-iceberg.md) | Hive→Iceberg, Parquet→Iceberg, in-place migration, validation |

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Hidden partitioning** | Decouples physical layout from query predicates — users filter on timestamps, engine translates to partition transforms |
| **Partition evolution** | Change partition strategy without rewriting existing data |
| **Deletion vectors** | Binary bitmap-based row-level deletes (v3) — faster merge-on-read |
| **Variant type** | Semi-structured data support (v3) for JSON-like payloads |
| **Audit columns** | Standard lineage columns: `dl_applied_by`, `dl_created_at`, `dl_updated_at` |

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| lakehouse-architect | All files | Format governance, table design, maintenance strategy |
| glue-engineer | patterns/* | ETL write strategies, schema evolution, testing |
| schema-designer | patterns/ddl-operations.md, patterns/schema-evolution.md | Migration SQL generation |
| spark-engineer | patterns/merge-operations.md, patterns/ddl-operations.md | Iceberg read/write in Spark |
