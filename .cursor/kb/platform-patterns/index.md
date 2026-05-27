# Localiza Platform Patterns Knowledge Base

> **Purpose**: Single source of truth for Localiza-specific conventions shared across skills — layer naming (raw/context/semantic), audit columns (`dl_*`), environments (hml/prod), squad/domain codes, bucket/path patterns, logging and exceptions.
> **MCP Validated:** 2026-04-20

## When to Consult

Read this KB when you need to decide:

- **Layer names** for databases, tables, or S3 paths (raw/context/semantic vs bronze/silver/gold).
- **Audit columns** that must be present on every Iceberg table (`dl_applied_by`, `dl_created_at`, `dl_updated_at`).
- **Environment suffix** for resources (should it be `hml`/`prod`? what's the S3 suffix?).
- **Naming conventions** for `project_name`, `job_name`, `lib_name`, `database_name`, table names, and emails.
- **Domain code** for a squad (ll, ds, sp, hal, cs, op, sc, it, …).
- **S3 bucket** pattern for a given layer and environment (and landing zone).
- **Ownership** fields: `team.name`, `businessOwner`, `technicalOwner`, and the `"Nome <email>"` format.
- **Logging / exception hierarchy** to adopt in Python jobs (python-json-logger + `ETLException`).

If you are generating an artifact (ODCS contract, Glue ETL, Lambda, EMR job), consult the relevant skill — skills **link here** instead of duplicating the rules.

## Quick Navigation

### Concepts (< 150 lines each)

| File | Purpose |
|------|---------|
| [concepts/layer-naming.md](concepts/layer-naming.md) | Canonical layer names (raw/context/semantic), medallion alias (bronze/silver/gold), normalization rule |
| [concepts/audit-columns.md](concepts/audit-columns.md) | `dl_applied_by`, `dl_created_at`, `dl_updated_at` — types, semantics, enforcement |
| [concepts/env-and-naming.md](concepts/env-and-naming.md) | Environments (hml/prod); `project_name` / `job_name` / `lib_name` / `database_name` / table kebab-case; `@localiza.com` |
| [concepts/domain-codes.md](concepts/domain-codes.md) | Squad/domain codes: ll, ds, sp, hal, cs, op, sc, it (hw → hal); open list |

### Patterns (< 200 lines each)

| File | Purpose |
|------|---------|
| [patterns/squad-and-ownership.md](patterns/squad-and-ownership.md) | Squad path; `team.name = 1 segmento`; `businessOwner` / `technicalOwner` format |
| [patterns/bucket-and-path-conventions.md](patterns/bucket-and-path-conventions.md) | Canonical S3 bucket pattern; landing zone; Glue script / artifact deploy paths |
| [patterns/logging-and-exceptions.md](patterns/logging-and-exceptions.md) | `python-json-logger` setup; `ETLException` hierarchy |

---

## Quick Reference

- [quick-reference.md](quick-reference.md) — Fast lookup tables (all defaults on one screen)

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Layers (canonical)** | `raw` → `context` → `semantic`. Accept medallion aliases (`bronze`/`silver`/`gold`) as input and **normalize** to canonical. |
| **Audit columns** | Every Iceberg table carries `dl_applied_by`, `dl_created_at`, `dl_updated_at` (timestamps in UTC). |
| **Environments** | `hml` / `prod` are canonical in resource names; `dev` is accepted as a local/development env (validator + templates) but never appears in AWS resource names. `uat` is **not** canonical and must be mapped to `hml`. |
| **Bucket pattern** | `m7-us-east-1-{layer}{-hml}` for layer buckets; `m7-us-east-1-landing-zone{-hml}` for landing (suffix `-hml` only in hml; prod has no suffix). |
| **Squad codes** | Two-letter codes: `ll` (Localiza Labs), `ds`, `sp`, `hal`, `cs`, `op`, `sc`, `it` — open list; `hw` historical → use `hal`. |
| **Emails** | Always `@localiza.com`. `team.name = 1 segmento` (no dots in the squad name). |
| **Logging** | `python-json-logger` with structured JSON logs. Exceptions inherit from `ETLException`. |

---

## Learning Path

| Level | Files |
|-------|-------|
| **Beginner** | concepts/layer-naming.md, concepts/env-and-naming.md |
| **Intermediate** | concepts/audit-columns.md, concepts/domain-codes.md |
| **Advanced** | patterns/bucket-and-path-conventions.md, patterns/squad-and-ownership.md, patterns/logging-and-exceptions.md |

---

## Agent Usage

| Agent / Skill | Primary Files | Use Case |
|---------------|---------------|----------|
| [skills/etl-scaffolding](../../skills/etl-scaffolding/SKILL.md) | concepts/layer-naming.md, patterns/bucket-and-path-conventions.md, patterns/logging-and-exceptions.md | Generate Glue ETL / EMR / Lambda projects with canonical layer names and buckets |
| [skills/data-contracts-builder](../../skills/data-contracts-builder/SKILL.md) | All files | Author ODCS contracts with correct `team`, `servers.location`, `customProperties` |
| [skills/spark-iceberg-fixtures](../../skills/spark-iceberg-fixtures/SKILL.md) | concepts/audit-columns.md, concepts/layer-naming.md | Ensure test fixtures assert audit columns and understand catalog aliasing |
| schema-designer, data-contract-author | concepts/audit-columns.md, patterns/squad-and-ownership.md | Design tables and contracts with required audit/ownership fields |
