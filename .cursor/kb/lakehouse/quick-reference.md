# Lakehouse Quick Reference

> Fast lookup tables. For code examples, see linked files.

## Table Format Comparison (2026)

| Feature | Iceberg v3 | DuckLake 0.3 |
|---------|-----------|----------|
| Format war status | **Winner** | Emerging |
| Schema evolution | Full + partition | Full (SQL-native) |
| Partition evolution | Yes (no rewrite) | N/A (columnar scan) |
| Time travel | Snapshot-based | Snapshot-based |
| Row-level deletes | Deletion vectors (v3) + position | Standard SQL |
| Merge-on-read | Yes | N/A |
| Semi-structured | Variant type (v3) | JSON/nested |
| Geospatial types | Geometry/Geography (v3) | Geometry (v0.3) |
| Engine support | Spark, Trino, DuckDB, Athena | DuckDB (+ Iceberg bridge) |
| v4 / Next | Proposed: content-addressable metadata, streaming commits | Active development |

## Catalog Comparison (2026)

| Feature | AWS Glue |
|---------|----------|
| Owner | AWS |
| Latest version | v4 |
| Multi-format | Iceberg, Hive |
| Multi-engine | Spark, Trino, Athena |
| Open source | No |
| Access control | IAM-based |
| Production readiness | High |

## When to Use What

| Scenario | Recommended |
|----------|-------------|
| Greenfield lakehouse | Iceberg v3 + AWS Glue Catalog |
| AWS-native ecosystem | Iceberg v3 + AWS Glue Catalog |
| Multi-engine (Spark + Trino + Athena) | Iceberg + AWS Glue Catalog |
| Single-node analytics (<500GB) | DuckLake 0.3 or DuckDB + Parquet |
| Dev/CI/CD testing | DuckLake (zero infra, fast, Iceberg interop) |

## Common Pitfalls

| Don't | Do |
|-------|-----|
| Skip compaction schedule | rewrite_data_files weekly |
| Unlimited snapshot retention | Set retention period (7-30 days) |
| Ignore small files | Monitor file count, compact when >1000 per partition |
| Use HMS as long-term Iceberg catalog | Migrate to AWS Glue Catalog |
| Run DuckLake for >500GB multi-user | Use Iceberg for distributed scale |
