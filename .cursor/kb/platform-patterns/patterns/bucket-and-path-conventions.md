# Bucket and Path Conventions (S3 naming, landing zone, deploy paths, `s3a` vs `s3`)

> **Purpose**: Single source of truth for how Localiza names S3 buckets, where data lands vs where code/artifacts deploy, and which URI scheme (`s3://` vs `s3a://`) each runtime must use.
> **Confidence**: 0.9
> **MCP Validated**: 2026-04-20

## When to Use

- Writing an ODCS `server.location` in a data contract (`data-contracts-builder`).
- Rendering `output_bucket` / `input_bucket` in an ETL `config.py` template (`etl-scaffolding`).
- Emitting the `LOCATION` clause of an Iceberg `CREATE TABLE` migration.
- Writing a `buildspec.yml` that uploads scripts/artifacts to the deploy bucket.
- Reviewing a PR that introduces any of the above and checking the bucket name against the canonical form.

## The Canonical Pattern

```text
Data buckets (where tables live)
─────────────────────────────────
raw / context / semantic      m7-us-east-1-{layer}{-hml|""}
landing zone                  m7-us-east-1-landing-zone{-hml|""}

Deploy buckets (where scripts/artifacts live)
─────────────────────────────────
Glue ETL / EMR scripts        m7-ds-glue-scripts{ENV}
EMR Spark scripts             m7-ds-emr-scripts{ENV}
Lambda artifacts              m7-ds-lambda-artifacts{ENV}
Athena query results          m7-athena-results-{env}
```

Two rules cover every case:

1. **`{layer}`** is always canonical (`raw` / `context` / `semantic`) — see [concepts/layer-naming.md](../concepts/layer-naming.md). Medallion inputs (`bronze` / `silver` / `gold`) are normalized **before** the bucket name is produced.
2. **Env suffix** is `-hml` in homolog and **empty** in prod — see [concepts/env-and-naming.md](../concepts/env-and-naming.md). There is no `-prod`, `-dev`, or `-uat` suffix anywhere.

## Data Buckets — Layer and Landing

### Layer buckets

| Env | `raw` | `context` | `semantic` |
|-----|-------|-----------|------------|
| `hml` | `m7-us-east-1-raw-hml` | `m7-us-east-1-context-hml` | `m7-us-east-1-semantic-hml` |
| `prod` | `m7-us-east-1-raw` | `m7-us-east-1-context` | `m7-us-east-1-semantic` |

Path inside the bucket is `{squad}/{table_name_kebab}/`:

```text
s3://m7-us-east-1-context-hml/ll/ds/sp/hal/vehicle-telemetry-daily/
                              │              │
                              └─ squad path  └─ table_name_kebab
```

`{squad}` is the Localiza squad path (`/`-separated domain codes, e.g. `ll/ds/sp/hal`). The path itself is not persisted in the contract — see [patterns/squad-and-ownership.md](squad-and-ownership.md).

### Landing zone

The landing zone is a **separate bucket** — it is *not* a sub-prefix of the `raw` bucket, and its name is `landing-zone`, not `landing`:

| Env | Landing bucket |
|-----|----------------|
| `hml` | `m7-us-east-1-landing-zone-hml` |
| `prod` | `m7-us-east-1-landing-zone` |

Typical path shape depends on the source system and is not standardized by this KB; a common convention is `s3://m7-us-east-1-landing-zone-hml/{source_system}/{dataset}/{yyyy}/{mm}/{dd}/`.

> External data lands here first. The `raw` layer reads from landing and writes to `m7-us-east-1-raw{-hml|""}`.

## Deploy Buckets — Scripts and Artifacts

Deploy buckets use a different naming scheme than data buckets — they are per-squad-family (`m7-ds-*`) and carry the env suffix as `{ENV}` substituted at deploy time by the CI/CD pipeline (typically empty for prod, `-hml` for homolog, matching the data-bucket convention).

### Glue ETL / Glue Python Shell / EMR Spark scripts

```text
s3://m7-ds-glue-scripts{ENV}/data-lake/data-processing/{squad}/{table_name_kebab}/
├── scripts/
│   ├── {job_name}.py
│   └── {project_name}-0.0.1-py3-none-any.whl
└── migrations/
    └── migrations.zip
```

EMR-Spark jobs use the parallel bucket `m7-ds-emr-scripts{ENV}` with the same internal layout.

### Lambda artifacts

```text
s3://m7-ds-lambda-artifacts{ENV}/{squad}/{project_name}/{project_name}.zip
```

The zip is a single self-contained package (handler + deps). The infra/trigger that points the Lambda function to this key is **not** produced by the `etl-scaffolding` skill.

### Athena query results

Per-env results bucket used as `stagingDir` in ODCS `athena_<env>` servers:

```text
s3://m7-athena-results-hml/
s3://m7-athena-results-prod/
```

## URI Scheme — `s3://` vs `s3a://`

The **scheme** depends on the runtime, not on the bucket:

| Runtime | Scheme | Rationale |
|---------|--------|-----------|
| `glue-etl` (Spark + Iceberg) | `s3a://` | Spark `hadoop-aws` uses `s3a` filesystem; required for Iceberg `S3FileIO` paths in `CREATE TABLE ... LOCATION`. |
| `emr-spark` (Spark + Iceberg) | `s3a://` | Same as above. |
| `glue-python-shell` (pandas / Spark-less) | `s3://` | No Hadoop FS; uses boto3/pandas/pyarrow, which speak native `s3`. |
| `lambda` (s3-parquet, no Spark) | `s3://` | Same — no Hadoop dependency. |

Rule of thumb: **if the job imports `pyspark` or runs on Glue/EMR Spark, use `s3a`. Otherwise use `s3`.**

### Examples

```python
# Glue ETL / EMR Spark — Iceberg writes
output_bucket = f"s3a://m7-us-east-1-{layer}{env_suffix}/{squad}"

# Lambda / Glue Python Shell — Parquet writes via pandas/awswrangler
output_bucket = f"s3://m7-us-east-1-{layer}{env_suffix}/{squad}"
```

> The **DDL** `LOCATION` clause always uses `s3://` (the catalog stores the canonical scheme; Spark resolves it to `s3a://` at runtime via the Hadoop FS mapping):
>
> ```sql
> CREATE TABLE m7_dl_context_hal.vehicle_telemetry_daily (...)
> USING iceberg
> LOCATION 's3://m7-us-east-1-context-hml/ll/ds/sp/hal/vehicle-telemetry-daily';
> ```

## Common Mistakes

| Wrong | Why | Correct |
|-------|-----|---------|
| `m7-us-east-1-context-layer-hml` | `-layer-` infix does not exist | `m7-us-east-1-context-hml` |
| `m7-us-east-1-raw-layer-prod` | No `-layer-`, no `-prod` | `m7-us-east-1-raw` |
| `m7-us-east-1-context-zone-hml` | `-zone` belongs only to `landing-zone` | `m7-us-east-1-context-hml` |
| `m7-us-east-1-semantic-zone` | Same — no `-zone` on layer buckets | `m7-us-east-1-semantic` |
| `m7-us-east-1-context-prod` | Prod has no suffix | `m7-us-east-1-context` |
| `m7-us-east-1-landing-zone-prod` | Prod has no suffix | `m7-us-east-1-landing-zone` |
| `m7-us-east-1-context-dev` / `-uat` | `dev` / `uat` are not canonical | `m7-us-east-1-context-hml` |
| `s3a://…` inside Lambda / Python Shell | No Hadoop FS available | `s3://…` |
| `s3://…` as `output_bucket` in Glue ETL Spark job | Iceberg via Spark needs `s3a` | `s3a://…` |

## Related

- [concepts/layer-naming.md](../concepts/layer-naming.md) — canonical `{layer}` values and the medallion-alias normalization
- [concepts/env-and-naming.md](../concepts/env-and-naming.md) — env suffix rules (`-hml` vs empty) and the broader naming system
- [patterns/squad-and-ownership.md](squad-and-ownership.md) — how `{squad}` is resolved into the path inside the bucket
- [.cursor/skills/etl-scaffolding/references/runtime-matrix.md](../../../skills/etl-scaffolding/references/runtime-matrix.md) — runtime comparison table (to be simplified to link here)
- [.cursor/skills/data-contracts-builder/references/infrastructure-servers.md](../../../skills/data-contracts-builder/references/infrastructure-servers.md) — how `location` is composed for `glue_<env>` / `s3_<env>` / `athena_<env>` servers
