# Localiza Platform Patterns Quick Reference

> Fast lookup tables. For rationale and full rules, see linked files.
> **MCP Validated:** 2026-04-20

## Layers (canonical)

| Canonical | Medallion alias | Purpose |
|-----------|-----------------|---------|
| `raw` | `bronze` | Landing-derived, minimally transformed |
| `context` | `silver` | Cleaned, conformed, business-ready |
| `semantic` | `gold` | Analytics-ready marts / KPIs |

> Accept `bronze`/`silver`/`gold` as input, **normalize** to canonical. See `concepts/layer-naming.md`.

## Environments & Bucket Pattern

| Env | Canonical in resource names? | Suffix | Layer bucket | Landing bucket |
|-----|------------------------------|--------|--------------|----------------|
| `hml` | ✅ yes | `-hml` | `m7-us-east-1-{layer}-hml` | `m7-us-east-1-landing-zone-hml` |
| `prod` | ✅ yes | *(none)* | `m7-us-east-1-{layer}` | `m7-us-east-1-landing-zone` |
| `dev` | ❌ local only | n/a | n/a (maps to `-hml` at boundary) | n/a (maps to `-hml` at boundary) |

> `hml`/`prod` are canonical in AWS resource names; `dev` is accepted as a local/development env (validator + template CLI default) but never appears in bucket / database / deploy path names. `uat` is **not** canonical. `{layer}` is always canonical. See `concepts/env-and-naming.md`, `patterns/bucket-and-path-conventions.md`.

## Audit Columns (required on every Iceberg table)

| Column | Type | Semantics |
|--------|------|-----------|
| `dl_applied_by` | `string` | Job/user that wrote the row |
| `dl_created_at` | `timestamp` (UTC) | First insert timestamp |
| `dl_updated_at` | `timestamp` (UTC) | Last merge/update timestamp |

## Squad / Domain Codes

| Code | Squad | Code | Squad |
|------|-------|------|-------|
| `ll` | Localiza Labs | `cs` | Customer Success |
| `ds` | Data Science | `op` | Operations |
| `sp` | Seminovos / Pricing | `sc` | Supply Chain |
| `hal` | Hardware / Access Layer (replaces `hw`) | `it` | IT |

> Open list. See `concepts/domain-codes.md`.

## Naming Conventions

| Field | Format | Example |
|-------|--------|---------|
| `database_name` | `{layer}_{squad}` | `context_ll` |
| `table_name` | kebab-case, no layer prefix | `vehicle-telemetry-daily` |
| `project_name` | `{squad}-{domain}-{purpose}` | `ll-fleet-ingestion` |
| `job_name` | `{project_name}-{layer}` | `ll-fleet-ingestion-context` |
| `lib_name` | `{squad}_{purpose}` (snake_case) | `ll_fleet_utils` |
| Email | `<user>@localiza.com` | `data-platform@localiza.com` |
| `team.name` (ODCS) | **1 segment** (squad code) | `ll` |
| `businessOwner` / `technicalOwner` | `"Nome Sobrenome <email@localiza.com>"` | — |

## Logging & Exceptions

| Tool | Purpose |
|------|---------|
| `python-json-logger` | Structured JSON logs (stdout) |
| `ETLException` | Root of custom exception hierarchy |

> See `patterns/logging-and-exceptions.md`.

## Decision Matrix

| Use Case | Choose |
|----------|--------|
| User typed `bronze` / `silver` / `gold` | Normalize to `raw` / `context` / `semantic` |
| Resource name in hml | Append `-hml` suffix |
| Resource name in prod | **No** suffix |
| S3 bucket `context` / prod | `m7-us-east-1-context` |
| Landing bucket in hml | `m7-us-east-1-landing-zone-hml` |
| `team.name` has dots | Reject — must be 1 segment |

## Common Pitfalls

| Don't | Do |
|-------|-----|
| `m7-us-east-1-{layer}-layer-prod` | `m7-us-east-1-{layer}` |
| `m7-us-east-1-{layer}-zone-hml` | `m7-us-east-1-{layer}-hml` |
| Use `dev` / `uat` in AWS resource names (bucket, database, deploy path) | Use only `hml` / `prod` (`dev` is local-only — validator/CLI default, never emitted to AWS names) |
| Email on `@localiza.com.br` / other | Always `@localiza.com` |
| `team.name = "ll.fleet"` | `team.name = "ll"` |
