# AWS EMR Knowledge Base

> **Purpose**: EMR Serverless Spark ETL patterns — pure `SparkSession` with Iceberg + Glue Catalog, ETL decomposition without `GlueContext`/`Job`, deploy via `m7-ds-emr-scripts{ENV}`
> **Sub-Domain of**: [aws](../index.md)
> **MCP Validated**: 2026-04-22

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/emr-serverless.md](concepts/emr-serverless.md) | EMR Serverless release 7.x, Spark 3.5, Python 3.11, wheel packaging, operational model |
| [concepts/spark-session-emr.md](concepts/spark-session-emr.md) | `SparkSession.builder` with Iceberg + Glue Catalog configs — **no** `GlueContext`, **no** `awsglue.job.Job` |

### Patterns (< 200 lines each)

| File | Purpose |
|------|---------|
| [patterns/emr-etl-decomposition.md](patterns/emr-etl-decomposition.md) | Args → ETLConfig → ETLContext (EMR variant) → Extract/Transform/Load; diffs vs Glue ETL |
| [patterns/emr-deploy.md](patterns/emr-deploy.md) | Build wheel + migrations, upload to `s3://m7-ds-emr-scripts{ENV}/...`; application/job-run submission stays with infra |

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **EMR Serverless** | Managed Spark (release 7.x, Spark 3.5, Python 3.11) with per-job capacity; no cluster lifecycle to manage |
| **Pure SparkSession** | EMR does not ship `awsglue` — `SparkSession.builder` sets Iceberg + `GlueCatalog` + `S3FileIO` directly |
| **No Job.init/commit** | Commits are implicit; `ETLContext.__exit__` simply calls `spark.stop()` |
| **Deploy bucket** | Artifacts go to `m7-ds-emr-scripts{ENV}` (parallel to `m7-ds-glue-scripts{ENV}`); infra wires the EMR Application + Job Run |

---

## When to Use EMR Serverless vs Glue ETL

| Factor | EMR Serverless | Glue ETL |
|--------|----------------|----------|
| Spark version | 3.5 (release 7.x) | 3.5.4 (Glue 5.0) |
| Python | 3.11 | 3.11 |
| `awsglue` SDK | ❌ not available | ✅ available |
| `GlueContext` / `Job.commit()` | ❌ | ✅ |
| Startup | ~60-90s | ~90-120s |
| Pricing | Per-vCPU-hour + per-GB-hour | Per-DPU-hour |
| Best fit | Heavy/long Spark jobs, custom Spark configs, Spark-native workloads | Catalog-integrated ETL, bookmarks, Glue Studio orchestration |

Use the cross-cutting [runtime matrix](../runtime-matrix.md) for the full comparison across all four runtimes (`glue-etl`, `emr-spark`, `glue-python-shell`, `lambda`).

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| pipeline-architect | [patterns/emr-etl-decomposition.md](patterns/emr-etl-decomposition.md), [../runtime-matrix.md](../runtime-matrix.md) | Runtime selection + orchestration design |
| aws-data-architect | [concepts/emr-serverless.md](concepts/emr-serverless.md), [../runtime-matrix.md](../runtime-matrix.md) | Platform/cost trade-offs |
| aws-deployer | [patterns/emr-deploy.md](patterns/emr-deploy.md) | `buildspec.yml` + S3 artifact layout |
| spark-engineer | [concepts/spark-session-emr.md](concepts/spark-session-emr.md) | Spark/Iceberg config tuning on EMR |

The [`etl-scaffolding`](../../../skills/etl-scaffolding/SKILL.md) skill is the **sole authority** for generating EMR Spark projects; this KB documents the concepts and patterns the skill materializes.
