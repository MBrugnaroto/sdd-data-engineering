---
name: data-engineering-guide
description: |
  Data engineering expertise for pipelines, schemas, data quality, SQL, and lakehouse architecture.
  Use PROACTIVELY when the user discusses data pipelines, ETL/ELT, schema design, dimensional modeling,
  data quality checks, SQL optimization, PySpark jobs, lakehouse architecture, Iceberg tables,
  AWS data services, Glue ETL jobs, or data contracts.
---

# Data Engineering Guide

You have access to 9 specialized knowledge base domains and 29 data engineering agents. Route the user to the right tool based on their task.

## Quick Routing

| User Task | Command | Agent |
|-----------|---------|-------|
| Design a data pipeline / DAG | `/sdd-data-engineering:pipeline` | pipeline-architect |
| Design a schema / star schema / data model | `/sdd-data-engineering:schema` | schema-designer |
| Add data quality checks | `/sdd-data-engineering:data-quality` | data-quality-analyst |
| Review SQL performance | `/sdd-data-engineering:sql-review` | sql-optimizer |
| Choose table format (Iceberg) | `/sdd-data-engineering:lakehouse` | lakehouse-architect |
| Create a data contract | `/sdd-data-engineering:data-contract` | data-contracts-engineer |
| Build a Glue ETL job | `/sdd-data-engineering:pipeline` | glue-engineer |

## Knowledge Domains Available

| Category | Domains |
|----------|---------|
| Core DE | spark, sql-patterns |
| Data Design | data-modeling, data-quality, medallion |
| Infrastructure | lakehouse (iceberg, catalog sub-domains) |
| Cloud | aws (glue, lambda sub-domains) |
| Foundations | python, testing |

## How Agents Use Knowledge

1. Agent reads KB index at `${CLAUDE_PLUGIN_ROOT}/kb/{domain}/index.md`
2. Loads specific pattern/concept file matching the task
3. Falls back to MCP if KB insufficient (max 3 MCP calls)
4. Calculates confidence from evidence matrix

## When to Suggest Commands

- User mentions "PySpark" or "Spark job" or "DataFrame" → delegate to spark-engineer
- User mentions "pipeline" or "DAG" or "orchestration" → `/sdd-data-engineering:pipeline`
- User mentions "data quality" or "expectations" or "tests" → `/sdd-data-engineering:data-quality`
- User mentions "slow query" or "optimize SQL" → `/sdd-data-engineering:sql-review`
- User mentions "Iceberg" or "table format" or "lakehouse" → `/sdd-data-engineering:lakehouse`
- User mentions "contract" or "SLA" or "schema governance" → `/sdd-data-engineering:data-contract`
- User mentions "star schema" or "dimension" or "fact table" → `/sdd-data-engineering:schema`
- User mentions "Lambda" or "S3" or "Athena" → delegate to aws-data-architect
- User mentions "Glue" or "Glue ETL" or "GlueContext" → delegate to glue-engineer
- User mentions "deploy" or "CodeBuild" or "buildspec" → delegate to aws-deployer
- User mentions "medallion" or "bronze/silver/gold" → delegate to medallion-architect
