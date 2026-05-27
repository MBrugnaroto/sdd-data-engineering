# Lakehouse Knowledge Base

> **Purpose**: Open table formats and catalogs — Iceberg v3, DuckLake, AWS Glue Catalog
> **MCP Validated**: 2026-04-16

## Sub-Domains

| Sub-Domain | Purpose | Index |
|------------|---------|-------|
| [iceberg/](iceberg/index.md) | Iceberg format spec, DDL, MERGE, time travel, maintenance, schema evolution, testing, migration | [iceberg/index.md](iceberg/index.md) |
| [catalog/](catalog/index.md) | AWS Glue Catalog configuration, IAM, multi-engine access | [catalog/index.md](catalog/index.md) |

## Top-Level Concepts

| File | Purpose |
|------|---------|
| [concepts/ducklake.md](concepts/ducklake.md) | DuckDB-based embedded lakehouse — sub-TB, local-first, Iceberg interop |

## Quick Reference

- [quick-reference.md](quick-reference.md) - Fast lookup tables (format comparison, catalog comparison, when to use what)

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Iceberg v3** | Production table format — hidden partitioning, deletion vectors, variant type, schema evolution |
| **AWS Glue Catalog** | Managed Iceberg catalog — IAM-integrated, multi-engine (Spark, Trino, Athena) |
| **DuckLake** | DuckDB-based lakehouse — dev/CI/CD testing, local analytics, Iceberg interop bridge |
| **Audit columns** | Standard lineage columns: `dl_applied_by`, `dl_created_at`, `dl_updated_at` |

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| lakehouse-architect | All sub-domains | Format governance, catalog setup, maintenance strategy |
| glue-engineer | iceberg/patterns/*, catalog/ | ETL write strategies, schema evolution, Glue catalog config |
| schema-designer | iceberg/patterns/ddl-operations.md, iceberg/patterns/schema-evolution.md | Migration SQL, table DDL |
| spark-engineer | iceberg/patterns/merge-operations.md, iceberg/patterns/ddl-operations.md | Iceberg read/write in Spark |
