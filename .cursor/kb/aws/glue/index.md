# AWS Glue Knowledge Base

> **Purpose**: AWS Glue ETL patterns — GlueContext lifecycle, Spark+Iceberg configs, ETL decomposition, structured logging, CodeBuild deploy
> **MCP Validated**: 2026-04-16

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/glue-context.md](concepts/glue-context.md) | GlueContext lifecycle, init/commit, context manager pattern |
| [concepts/spark-configs.md](concepts/spark-configs.md) | Spark configurations for Glue+Iceberg: extensions, catalogs, S3FileIO |
| [concepts/python-shell.md](concepts/python-shell.md) | Glue Python Shell jobs — boto3, no Spark dependency |

### Patterns (< 200 lines each)

| File | Purpose |
|------|---------|
| [patterns/etl-pipeline.md](patterns/etl-pipeline.md) | ETL decomposition: Args, ETLConfig, ETLContext, Extract, Transform, Load |
| [patterns/codebuild-deploy.md](patterns/codebuild-deploy.md) | Build, package, deploy Glue jobs via CodeBuild + S3 |
| [patterns/structured-logging.md](patterns/structured-logging.md) | JSON structured logging for CloudWatch with python-json-logger |
| [patterns/testing-glue-jobs.md](patterns/testing-glue-jobs.md) | Mock GlueContext, stage-by-stage testing, local Iceberg integration tests |

### Specs (Machine-Readable)

| File | Purpose |
|------|---------|
| [specs/glue-job-config.yaml](specs/glue-job-config.yaml) | Default Glue job config, Spark defaults, IAM patterns |

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **ETL Decomposition** | Separate Args, Config, Context, Extract, Transform, Load into dataclass-based modules |
| **GlueContext Lifecycle** | `init_glue_spark_contexts()` → process → `Job.commit()` → `spark.stop()` via context manager |
| **Spark+Iceberg Config** | Iceberg extensions, GlueCatalog, S3FileIO, KryoSerializer, vectorized reader |
| **Structured Logging** | JSON logs for CloudWatch via `python-json-logger` with field renaming |
| **CodeBuild Deploy** | `build.sh` packages wheels + migration zips; `buildspec.yml` deploys to S3 |

---

## Learning Path

| Level | Files |
|-------|-------|
| **Beginner** | concepts/glue-context.md, concepts/spark-configs.md |
| **Intermediate** | patterns/etl-pipeline.md, patterns/structured-logging.md |
| **Advanced** | patterns/codebuild-deploy.md, patterns/testing-glue-jobs.md |

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| glue-engineer | All files | Glue ETL scaffolding, lifecycle, configs |
| pipeline-architect | patterns/etl-pipeline.md | Pipeline design, orchestration handoff |
| aws-deployer | patterns/codebuild-deploy.md, specs/* | Deployment, CI/CD |
| spark-engineer | concepts/spark-configs.md | Spark config tuning for Glue |
