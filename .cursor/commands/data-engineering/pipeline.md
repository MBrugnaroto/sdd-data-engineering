---
name: pipeline
description: Pipeline orchestration (DAG, Workflows, triggers) — delegates to pipeline-architect
---

# Pipeline Command

> Design a data pipeline **orchestration** — DAG, dependencies, triggers (AWS Step Functions, Glue Workflows, EventBridge).

Para **gerar a estrutura de um projeto ETL** (Args/Config/Context/E/T/L, tests, build), use [`/scaffold`](./scaffold.md) — wrapper sobre a skill `etl-scaffolding`.

## Usage

```bash
/pipeline <description-or-file>
```

## Examples

```bash
/pipeline "Daily orders ETL from S3 raw to Iceberg silver — hourly refresh"
/pipeline "S3 events → Lambda → PySpark → Iceberg with EventBridge trigger"
/pipeline requirements/pipeline-spec.md
```

---

## What This Command Does

1. Invokes the **pipeline-architect** agent
2. Analyzes your description or requirements file
3. Loads KB patterns from `aws`, `spark`, `lakehouse`, `medallion`, and `aws/runtime-matrix.md`
4. Generates:
   - DAG topology (AWS Step Functions or Glue Workflows)
   - Task definitions with dependencies
   - Error handling and retry configuration
   - Trigger patterns for scheduling (EventBridge rules, S3 events)
   - Runtime recommendation (Glue ETL / EMR Spark / Python Shell / Lambda) based on the matrix

## Agent Delegation

| Agent | Role |
|-------|------|
| `pipeline-architect` | Primary — orchestration design, task DAG, triggers |
| `spark-engineer` | Escalation — when pipeline includes PySpark jobs |
| `aws-data-architect` | Escalation — when AWS service selection is needed |
| `lambda-builder` | Escalation — when event-driven Lambda handlers are part of the DAG |

> **Scaffolding de código** (projeto inteiro, arquivos por runtime) **não** é escopo deste comando. Se o usuário pedir a criação do projeto ETL em si, redirecione para `/scaffold` (skill `etl-scaffolding`).

## KB Domains Used

- `aws` — Step Functions, Glue Workflows, EventBridge, runtime matrix
- `spark` — PySpark job patterns, session management
- `lakehouse` — Iceberg table operations, schema evolution, catalog config
- `medallion` — Bronze/Silver/Gold stage patterns
- `data-quality` — quality gates between pipeline stages

## Output

The agent generates orchestration artifacts (Step Functions state machines, Glue Workflows definitions, EventBridge rules) and a summary of the DAG with task dependencies, retry policies, and trigger configuration. It does **not** produce job source code — that is handled by `/scaffold`.
