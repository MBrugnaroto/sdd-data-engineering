# AWS Lambda Knowledge Base

> **Purpose**: AWS Lambda serverless functions with Python handlers, S3 triggers, and data processing
> **MCP Validated**: 2026-02-17
> **Last Updated**: 2026-04-22 (infra scope moved to platform team — see Scope note below)

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/lambda-handler.md](concepts/lambda-handler.md) | Python handler function patterns and best practices |
| [concepts/lambda-event-shape.md](concepts/lambda-event-shape.md) | Event and context payload shapes |
| [concepts/s3-triggers.md](concepts/s3-triggers.md) | S3 event notifications and trigger configuration |
| [concepts/layers.md](concepts/layers.md) | Lambda layers for dependencies (pandas, pyarrow) |

### Patterns (< 200 lines each)

| File | Purpose |
|------|---------|
| [patterns/data-job.md](patterns/data-job.md) | Polars/Athena data-job pattern writing to S3/Iceberg |
| [patterns/file-processing.md](patterns/file-processing.md) | S3 file processing pipeline end-to-end |
| [patterns/error-handling.md](patterns/error-handling.md) | DLQ, retries, and structured error handling |
| [patterns/powertools-logging.md](patterns/powertools-logging.md) | AWS Powertools structured JSON logging |
| [patterns/parquet-output.md](patterns/parquet-output.md) | Write Parquet files to S3 with pyarrow |

---

## Scope

Provisioning de Lambda function, IAM e SAM templates **não é escopo desta KB** — ficam com o time de infra. Esta KB cobre apenas o que roda **dentro** da função (handler, event shape, triggers, layers, data-job patterns).

---

## Quick Reference

- [quick-reference.md](quick-reference.md) - Fast lookup tables

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Lambda Handler** | Entry point function receiving event and context objects |
| **Event Shape** | Structure of the `event` and `context` payloads |
| **S3 Triggers** | Event-driven invocation from S3 object operations |
| **Layers** | Shared dependency packages (pandas, pyarrow, Powertools) |

---

## Learning Path

| Level | Files |
|-------|-------|
| **Beginner** | concepts/lambda-handler.md, concepts/lambda-event-shape.md |
| **Intermediate** | concepts/s3-triggers.md, patterns/file-processing.md |
| **Advanced** | patterns/data-job.md, patterns/parquet-output.md, patterns/powertools-logging.md |

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| lambda-builder | patterns/data-job.md, patterns/file-processing.md, patterns/parquet-output.md | Build S3-triggered data processing Lambdas |
