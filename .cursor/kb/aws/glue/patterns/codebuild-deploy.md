# CodeBuild Deployment Pattern

> **Purpose**: build.sh packaging (pip wheel + migration zip), buildspec.yml for CodeBuild, S3 script layout, environment-based LOCATION substitution
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-16

## Overview

Glue Spark ETL jobs are deployed via AWS CodeBuild. The `build.sh` script packages the job library as a Python wheel and migrations as a zip archive, then uploads both to a conventional S3 path. The `buildspec.yml` drives the CodeBuild pipeline, parameterized by environment (dev, hml, prod).

## S3 Script Layout Convention

```text
s3://m7-ds-glue-scripts-{env}/
└── data-lake/
    └── data-processing/
        └── {squad}/
            └── {table_name}/
                ├── scripts/
                │   └── {job_name}.py        # pipeline entry point
                ├── {job_name}_lib-1.0-py3-none-any.whl
                └── migrations.zip
```

Example for `fleet_positions` in `hml`:

```text
s3://m7-ds-glue-scripts-hml/data-lake/data-processing/fleet/fleet_positions/
├── scripts/
│   └── fleet_positions.py
├── fleet_positions_lib-1.0-py3-none-any.whl
└── migrations.zip
```

## build.sh

```bash
#!/bin/bash
set -euo pipefail

ENV="${1:?Usage: build.sh <env>}"
TABLE_NAME="${2:?Usage: build.sh <env> <table_name>}"
SQUAD="${3:?Usage: build.sh <env> <squad>}"

JOB_NAME="${TABLE_NAME//-/_}"
S3_PREFIX="s3://m7-ds-glue-scripts-${ENV}/data-lake/data-processing/${SQUAD}/${TABLE_NAME}"

echo "==> Building wheel for ${JOB_NAME}_lib"
pip wheel . \
    --no-deps \
    --wheel-dir dist/ \
    --quiet

echo "==> Packaging migrations"
zip -r dist/migrations.zip migrations/

echo "==> Deploying to ${S3_PREFIX}"
aws s3 cp "pipeline/${JOB_NAME}.py" "${S3_PREFIX}/scripts/${JOB_NAME}.py"
aws s3 cp "dist/${JOB_NAME}_lib-1.0-py3-none-any.whl" \
    "${S3_PREFIX}/${JOB_NAME}_lib-1.0-py3-none-any.whl"
aws s3 cp "dist/migrations.zip" "${S3_PREFIX}/migrations.zip"

echo "==> Deploy complete: ${S3_PREFIX}"
```

## buildspec.yml

```yaml
version: 0.2

env:
  parameter-store:
    ENV: /glue-jobs/environment

phases:
  install:
    runtime-versions:
      python: 3.11
    commands:
      - pip install --upgrade pip setuptools wheel

  build:
    commands:
      - bash build.sh "$ENV" "$TABLE_NAME" "$SQUAD"

  post_build:
    commands:
      - echo "Build completed at $(date)"
```

## Environment-Based LOCATION Substitution

Iceberg table LOCATION paths differ per environment. Migration SQL files use a placeholder that `build.sh` or the runner substitutes:

```sql
-- 0001-create-table.sql
CREATE TABLE IF NOT EXISTS {database_name}.{table_name} (
    ...
)
LOCATION 's3://{output_bucket}/{squad}/{table_name}'
TBLPROPERTIES ('table_type' = 'ICEBERG');
```

The `ETLConfig` resolves `output_bucket` from `layer` + `env_suffix` following the canonical Localiza pattern (see [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md)):

| Environment | Bucket (layer = `context`) |
|-------------|---------------------------|
| hml | `m7-us-east-1-context-hml` |
| prod | `m7-us-east-1-context` |

No `dev` suffix is used — local runs target `hml`. Buckets never contain `-layer-` or `-zone-` infixes.

## Project Directory Structure

```text
my-glue-etl-job/
├── pipeline/
│   └── job_name.py                  # entry point
├── src/
│   └── job_name_lib/
│       ├── __init__.py
│       ├── args.py
│       ├── config.py
│       ├── context.py
│       ├── etl/
│       │   ├── __init__.py
│       │   ├── extract.py
│       │   ├── transform.py
│       │   └── load.py
│       └── utils/
│           ├── __init__.py
│           ├── exceptions.py
│           ├── logging.py
│           └── schema_evolution_runner.py
├── migrations/
│   ├── 0001-create-table.sql
│   └── 0002-add-columns.sql
├── tests/
│   ├── conftest.py
│   └── src/
│       └── job_name_lib/
│           ├── __init__.py
│           ├── test_args.py
│           ├── test_config.py
│           ├── test_context.py
│           ├── etl/
│           │   ├── __init__.py
│           │   ├── test_extract.py
│           │   ├── test_transform.py
│           │   └── test_load.py
│           └── utils/
│               ├── __init__.py
│               ├── test_exceptions.py
│               └── test_logging.py
├── build.sh
├── buildspec.yml
├── setup.cfg
└── pyproject.toml
```

## setup.cfg

```ini
[metadata]
name = job_name_lib
version = 1.0
description = Glue ETL for table_name

[options]
packages = find:
package_dir =
    = src
include_package_data = True
python_requires = >=3.10

[options.packages.find]
where = src

[options.package_data]
* = *.sql
```

## Common Mistakes

### Wrong

```bash
# Deploying the entire src/ directory instead of a wheel
aws s3 sync src/ s3://glue-scripts/job/
```

### Correct

```bash
# Package as a wheel — Glue's --extra-py-files expects .whl or .zip
pip wheel . --no-deps --wheel-dir dist/
aws s3 cp dist/job_lib-1.0-py3-none-any.whl s3://glue-scripts/job/
```

## Related

- [etl-pipeline pattern](etl-pipeline.md)
- [schema-evolution (Iceberg)](../../../lakehouse/iceberg/patterns/schema-evolution.md)
- [glue-job-config spec](../specs/glue-job-config.yaml)
