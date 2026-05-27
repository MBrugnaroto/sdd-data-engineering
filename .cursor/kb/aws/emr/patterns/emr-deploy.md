# EMR Serverless — Deploy (artifacts to S3)

> **Purpose**: `build.sh` + `buildspec.yml` pattern that packages an EMR Spark project as wheel + migrations.zip and uploads the artifacts to `s3://m7-ds-emr-scripts{ENV}/...`
> **Confidence**: 0.85
> **MCP Validated**: 2026-04-22

## Overview

An EMR Spark project deploys **only its artifacts** to S3; the EMR Serverless Application definition, the Job Run JSON, and the triggering mechanism (schedule, event) are owned by the infra team. The skill and this pattern stop at the S3 upload — everything downstream is wired outside the project repo.

The deploy bucket for EMR Spark is `m7-ds-emr-scripts{ENV}` (parallel to `m7-ds-glue-scripts{ENV}` for Glue ETL). See [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md) for the full bucket/path spec.

## `build.sh` (EMR variant)

Generates the same artifacts as Glue ETL — wheel + `migrations.zip` under `target/`:

```bash
#!/usr/bin/env bash
set -euo pipefail

rm -rf build target
mkdir -p target

python -m pip install --upgrade build
python -m build --wheel --outdir target/

if [ -d "migrations" ]; then
    (cd migrations && zip -r "../target/migrations.zip" .)
fi

cp "pipeline/{job_name}.py" "target/{job_name}.py"
```

Output layout:

```text
target/
├── {job_name}.py
├── {project_name}-0.0.1-py3-none-any.whl
└── migrations.zip          # only if migrations/ exists
```

## `buildspec.yml` (EMR variant)

Uploads the artifacts to `m7-ds-emr-scripts{ENV}`:

```yaml
version: 0.2

env:
  variables:
    PROJECT_NAME: "{project_name}"
    JOB_NAME: "{job_name}"
    SQUAD: "{squad}"
    TABLE: "{table_name_kebab}"

phases:
  install:
    runtime-versions:
      python: 3.11
    commands:
      - pip install --upgrade pip build
  pre_build:
    commands:
      - chmod +x build.sh
  build:
    commands:
      - ./build.sh
  post_build:
    commands:
      - DEST="s3://m7-ds-emr-scripts${ENV}/data-lake/data-processing/${SQUAD}/${TABLE}"
      - aws s3 cp "target/${JOB_NAME}.py" "${DEST}/scripts/${JOB_NAME}.py"
      - aws s3 cp "target/${PROJECT_NAME}-0.0.1-py3-none-any.whl" "${DEST}/scripts/"
      - if [ -f "target/migrations.zip" ]; then aws s3 cp "target/migrations.zip" "${DEST}/migrations/migrations.zip"; fi
```

`${ENV}` is substituted by the CI/CD pipeline — empty string for prod, `-hml` for homolog (matches the data-bucket convention; see [env-and-naming](../../../platform-patterns/concepts/env-and-naming.md)).

## S3 Artifact Layout

```text
s3://m7-ds-emr-scripts{ENV}/data-lake/data-processing/{squad}/{table_name_kebab}/
├── scripts/
│   ├── {job_name}.py                           # entryPoint for sparkSubmit
│   └── {project_name}-0.0.1-py3-none-any.whl   # --py-files
└── migrations/
    └── migrations.zip                           # --archives …#migrations
```

## Hand-off to Infra (out of scope for the project repo)

The infra team consumes the S3 artifacts by authoring (and maintaining) the EMR Serverless Job Run JSON. For reference only — this JSON is **not** produced by the skill or the data-project repo:

```json
{
  "applicationId": "…",
  "executionRoleArn": "…",
  "jobDriver": {
    "sparkSubmit": {
      "entryPoint": "s3://m7-ds-emr-scripts/data-lake/data-processing/{squad}/{table}/scripts/{job_name}.py",
      "entryPointArguments": ["--env", "prod", "--start_date", "…"],
      "sparkSubmitParameters": "--py-files s3://m7-ds-emr-scripts/.../{project_name}-0.0.1-py3-none-any.whl --archives s3://m7-ds-emr-scripts/.../migrations.zip#migrations"
    }
  }
}
```

This boundary is deliberate: data teams own job code + artifacts; platform/infra owns Applications, Job Runs, scheduling, and IAM.

## Related

- [emr-serverless concept](../concepts/emr-serverless.md)
- [emr-etl-decomposition pattern](./emr-etl-decomposition.md)
- [bucket-and-path-conventions](../../../platform-patterns/patterns/bucket-and-path-conventions.md) — `m7-ds-emr-scripts{ENV}` naming
- [glue codebuild-deploy pattern](../../glue/patterns/codebuild-deploy.md) — parallel flow for Glue ETL
