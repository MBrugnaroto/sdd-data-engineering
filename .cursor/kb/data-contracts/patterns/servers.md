# Servers & Infrastructure Section

> **Purpose**: The `servers[]` block — where the dataset physically lives. Common fields for every server, `type`-specific fields for `glue` / `athena` / `s3`, and the Localiza convention for declaring `hml` + `prod` pairs with canonical bucket composition.
> **MCP Validated**: 2026-04-21

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/infrastructure-servers/

> Localiza platform conventions (bucket names, `{layer}`, `{env}`, `database_name` pattern, path composition) live in platform-patterns:
> - [../../platform-patterns/patterns/bucket-and-path-conventions.md](../../platform-patterns/patterns/bucket-and-path-conventions.md) — canonical `location` composition
> - [../../platform-patterns/concepts/env-and-naming.md](../../platform-patterns/concepts/env-and-naming.md) — canonical `environment` values
> - [../../platform-patterns/concepts/layer-naming.md](../../platform-patterns/concepts/layer-naming.md) — `raw` / `context` / `semantic`

## When to Use

- Adding `servers[]` to publish where consumers can read the dataset (default opt-in in Localiza)
- Declaring `hml` + `prod` pairs for an Iceberg table
- Documenting the landing-zone S3 bucket for a raw ingest

## Common Fields (every server)

| Field | Required | Description |
|-------|----------|-------------|
| `server` | Yes | Stable identifier of the server (`glue-prod-us-east-1`) |
| `type` | Yes | `glue`, `athena`, `s3`, `snowflake`, … |
| `id` | No | UUID |
| `description` | No | Free-text description |
| `environment` | No | Canonical Localiza: `hml` or `prod` (see below) |
| `roles` | No | Roles with access |
| `customProperties` | No | — |

The ODCS enum accepts `dev` / `uat` / `preprod`, but Localiza artifacts emit **only** `hml` and `prod`. Map `dev` / `uat` → `hml` before writing. See [../../platform-patterns/concepts/env-and-naming.md](../../platform-patterns/concepts/env-and-naming.md).

## Types Most Used at Localiza

### `glue` — AWS Glue Catalog

```yaml
- id: glue_prod
  server: glue-prod-us-east-1
  type: glue
  environment: prod
  account: "123456789012"
  database: m7_dl_context_hal
  location: s3://m7-us-east-1-context/ll/ds/sp/hal/inventario-veiculos
  format: parquet
```

Required type-specific: `account`, `database`. Optional: `location`, `format`.

`location` follows `s3://m7-us-east-1-{layer}{-hml|""}/{squad}/{table_name_kebab}`. Composition rules centralized in [../../platform-patterns/patterns/bucket-and-path-conventions.md](../../platform-patterns/patterns/bucket-and-path-conventions.md).

### `athena`

```yaml
- id: athena_prod
  server: athena-prod-us-east-1
  type: athena
  environment: prod
  schema: m7_dl_context_hal
  catalog: AwsDataCatalog
  regionName: us-east-1
  stagingDir: s3://m7-athena-results-prod/
```

Required type-specific: `schema`. Optional: `stagingDir`, `catalog`, `regionName`.

### `s3` — raw files

```yaml
- id: raw_bucket
  server: raw-bucket-prod
  type: s3
  environment: prod
  location: s3://m7-us-east-1-landing-zone/{source_system}/{dataset}/
  format: parquet
```

Required type-specific: `location`. Optional: `endpointUrl`, `format`, `delimiter`.

For external raw ingest, use the **landing zone** bucket (`m7-us-east-1-landing-zone{-hml|""}`), not the layer bucket.

### Other types

`api`, `azure`, `bigquery`, `clickhouse`, `cloudsql`, `databricks`, `db2`, `denodo`, `dremio`, `duckdb`, `hive`, `impala`, `informix`, `kafka`, `kinesis`, `local`, `mysql`, `oracle`, `postgres`, `postgresql`, `presto`, `pubsub`, `redshift`, `sftp`, `snowflake`, `sqlserver`, `synapse`, `trino`, `vertica`, `zen`, `custom`. Refer to the ODCS spec for each type's specific fields.

## Implementation — canonical `hml` + `prod` pair (Iceberg on Glue)

**Homolog (`hml`):**

```yaml
servers:
  - id: glue_hml
    server: glue-hml-us-east-1
    type: glue
    environment: hml
    account: "123456789012"
    database: m7_dl_context_hal
    location: s3://m7-us-east-1-context-hml/ll/ds/sp/hal/inventario-veiculos
    format: parquet

  - id: athena_hml
    server: athena-hml-us-east-1
    type: athena
    environment: hml
    schema: m7_dl_context_hal
    catalog: AwsDataCatalog
    regionName: us-east-1
    stagingDir: s3://m7-athena-results-hml/
```

**Production (`prod`):** same shape, but **no** `-hml` suffix on the layer bucket and `-prod` on `athena-results`:

```yaml
  - id: glue_prod
    server: glue-prod-us-east-1
    type: glue
    environment: prod
    account: "123456789012"
    database: m7_dl_context_hal
    location: s3://m7-us-east-1-context/ll/ds/sp/hal/inventario-veiculos
    format: parquet

  - id: athena_prod
    server: athena-prod-us-east-1
    type: athena
    environment: prod
    schema: m7_dl_context_hal
    catalog: AwsDataCatalog
    regionName: us-east-1
    stagingDir: s3://m7-athena-results-prod/
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `environment` | omit | Always emit `hml` or `prod` when present |
| `format` | `parquet` | Iceberg tables on Glue |
| `stagingDir` | `s3://m7-athena-results-{env}/` | Convention for Athena workgroup staging |

## Multi-environment Contracts

ODCS allows the same dataset to declare `hml` + `prod` servers with **identical** schemas. This is the Localiza default: the contract is the **same truth** in every environment; only `location` / `database` / `stagingDir` vary, following the composition rules centralized in platform-patterns.

## See Also

- [../../platform-patterns/patterns/bucket-and-path-conventions.md](../../platform-patterns/patterns/bucket-and-path-conventions.md) — canonical S3 paths
- [../../platform-patterns/concepts/layer-naming.md](../../platform-patterns/concepts/layer-naming.md) — `raw` / `context` / `semantic`
- [../../platform-patterns/concepts/env-and-naming.md](../../platform-patterns/concepts/env-and-naming.md) — env value vocabulary
- [team-and-ownership.md](team-and-ownership.md) — `roles[]` that can be attached to a server
- [fundamentals.md](fundamentals.md) — `dataProduct` pairs `{database}.{table}` with the servers list
