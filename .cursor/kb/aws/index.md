# AWS Knowledge Base

> **Purpose**: AWS serverless and data services for processing and analytics
> **Sub-Domains**: Lambda, Glue, EMR
> **Cross-cutting**: [runtime-matrix.md](runtime-matrix.md) — side-by-side of the 4 runtimes used for data jobs
> **Last Updated**: 2026-04-22

## Sub-Domains

| Domain | Path | Purpose | Agents |
|--------|------|---------|--------|
| [Lambda](lambda/index.md) | `aws/lambda/` | Serverless functions, S3 triggers, data-job archetype | lambda-builder, pipeline-architect |
| [Glue](glue/index.md) | `aws/glue/` | Spark ETL pipelines, GlueContext lifecycle, Iceberg configs, Python Shell jobs, CodeBuild deploy | glue-engineer, pipeline-architect |
| [EMR](emr/index.md) | `aws/emr/` | EMR Serverless Spark ETL — pure `SparkSession` with Iceberg + Glue Catalog; deploy via `m7-ds-emr-scripts{ENV}` | pipeline-architect, aws-data-architect, aws-deployer |

## Cross-Cutting References

| File | Purpose | Consumers |
|------|---------|-----------|
| [runtime-matrix.md](runtime-matrix.md) | Side-by-side comparison of `glue-etl`, `emr-spark`, `glue-python-shell`, `lambda` — bootstrap, args, ETL structure, build, bucket pattern | pipeline-architect, aws-data-architect, etl-scaffolding skill |

## AWS Data Services Overview (2025-2026)

| Service | Latest Version | Key Update |
|---------|---------------|------------|
| **AWS Lambda** | Python 3.14 runtime | Managed instances for steady-state traffic, SnapStart for Python |
| **AWS Glue** | 5.0 GA | Spark 3.5.4, Python 3.11, Iceberg 1.7.1, Lake Formation FGAC |
| **EMR Serverless** | release 7.x | Spark 3.5, Python 3.11, Iceberg 1.7 |
| **MWAA** | Airflow 3.0 GA | Redesigned UI, event-driven scheduling, Task SDK, Python 3.12 |
| **SAM CLI** | Finch support | `sam sync --watch`, `sam build --watch` (proposed), package performance flags |

## Quick Navigation

### Lambda

| Type | Files |
|------|-------|
| Concepts | [lambda-handler](lambda/concepts/lambda-handler.md), [s3-triggers](lambda/concepts/s3-triggers.md), [layers](lambda/concepts/layers.md), [lambda-event-shape](lambda/concepts/lambda-event-shape.md) |
| Patterns | [file-processing](lambda/patterns/file-processing.md), [error-handling](lambda/patterns/error-handling.md), [powertools-logging](lambda/patterns/powertools-logging.md), [parquet-output](lambda/patterns/parquet-output.md), [data-job](lambda/patterns/data-job.md) |

### Glue

| Type | Files |
|------|-------|
| Concepts | [glue-context](glue/concepts/glue-context.md), [spark-configs](glue/concepts/spark-configs.md), [python-shell](glue/concepts/python-shell.md) |
| Patterns | [etl-pipeline](glue/patterns/etl-pipeline.md), [codebuild-deploy](glue/patterns/codebuild-deploy.md), [structured-logging](glue/patterns/structured-logging.md), [testing-glue-jobs](glue/patterns/testing-glue-jobs.md) |
| Specs | [glue-job-config.yaml](glue/specs/glue-job-config.yaml) |

### EMR

| Type | Files |
|------|-------|
| Concepts | [emr-serverless](emr/concepts/emr-serverless.md), [spark-session-emr](emr/concepts/spark-session-emr.md) |
| Patterns | [emr-etl-decomposition](emr/patterns/emr-etl-decomposition.md), [emr-deploy](emr/patterns/emr-deploy.md) |
