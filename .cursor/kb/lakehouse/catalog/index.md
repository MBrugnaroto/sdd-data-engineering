# Catalog Sub-Domain

> **Purpose**: Lakehouse catalog configuration — AWS Glue Catalog as the primary managed catalog
> **MCP Validated**: 2026-04-16

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/glue-catalog-config.md](concepts/glue-catalog-config.md) | AWS Glue Catalog setup, Spark properties, IAM, multi-engine access |

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **AWS Glue Catalog** | Managed catalog service — IAM-integrated, multi-engine (Spark, Trino, Athena), zero-ops |
| **REST Catalog** | Apache standard (Polaris TLP) — mentioned for awareness, not the primary path |

---

## Agent Usage

| Agent | Primary Files | Use Case |
|-------|---------------|----------|
| lakehouse-architect | concepts/glue-catalog-config.md | Catalog governance, multi-engine access |
| glue-engineer | concepts/glue-catalog-config.md | Spark catalog configuration in ETL jobs |
