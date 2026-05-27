# Environments and Naming (`hml` / `prod`, project / job / lib / database / table)

> **Purpose**: Canonical environment values (`hml`, `prod`) and the naming system used across every Localiza platform artifact — `project_name`, `job_name`, `lib_name`, `database_name`, `table_name` / `table_name_kebab`, and the default `@localiza.com` email domain.
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-20

## Overview

Localiza platform resources live in exactly **two canonical environments** — `hml` (homolog) and `prod`. The value `dev` is accepted as a **local/development** environment (validator default and template CLI default for developer workflows) but **never** appears in AWS resource names (bucket, Glue database, deploy path). Legacy values like `uat` are not canonical for resource names and must be mapped to `hml` before being written anywhere (bucket name, Glue database, deploy path, ODCS `server.environment`). Every name emitted by a skill also follows a deterministic derivation chain anchored in `project_name`, so once the user confirms the project slug the rest is computed — not guessed.

## The Concept

```text
project_name   (kebab-case, optional "m7-" prefix)   →   m7-ds-inventario-veiculos
job_name       = project_name.replace("-", "_")      →   m7_ds_inventario_veiculos
lib_name       = f"{job_name}_lib"                   →   m7_ds_inventario_veiculos_lib
database_name  = f"m7_dl_{layer}_{domain}"           →   m7_dl_context_ds
table_name     (snake_case, no layer prefix)         →   veiculos_posicao_diaria
table_name_kebab = table_name.replace("_", "-")      →   veiculos-posicao-diaria

env       ∈ {hml, prod}          (canonical in resource names; uat → hml)
env_local ∈ {dev}                (local/developer workflows only; never in AWS resource names)
email     = <user>@localiza.com  (warn on other domains, don't reject)
```

Reference implementation: `generate.py` of the `etl-scaffolding` skill derives `job_name` / `lib_name` from `project_name`; `validate.py` of the `data-contracts-builder` skill enforces the `database_name` pattern as a suggestion.

## Quick Reference

| Field | Rule | Regex / format | Example |
|-------|------|----------------|---------|
| `project_name` | kebab-case slug, `m7-` prefix optional | `^[a-z0-9]+(-[a-z0-9]+)*$` | `m7-ds-inventario-veiculos` |
| `job_name` | `project_name` with `_` instead of `-` | snake_case | `m7_ds_inventario_veiculos` |
| `lib_name` | `{job_name}_lib` | snake_case | `m7_ds_inventario_veiculos_lib` |
| `database_name` | `m7_dl_{layer}_{domain}` (suggestion) | snake_case | `m7_dl_context_hal` |
| `table_name` | snake_case, no layer prefix | snake_case | `vehicle_telemetry_daily` |
| `table_name_kebab` | `table_name` with `-` instead of `_` | kebab-case | `vehicle-telemetry-daily` |
| `env` | enum (canonical in resource names) | `hml` \| `prod` | `prod` |
| `env_default` | enum (local/validator) | `dev` \| `hml` \| `prod` (default `dev`) | `dev` |
| `author_email` / owners | default domain `@localiza.com` | `<local>@localiza.com` | `fulana.silva@localiza.com` |

> `{layer}` is always canonical (`raw` / `context` / `semantic`) — see [layer-naming.md](layer-naming.md). `{domain}` is a squad/domain code — see [domain-codes.md](domain-codes.md).

## Environments — `hml` / `prod` Canonical, `dev` Local-Only

| Value | Canonical in resource names? | Where it appears | Legacy input → map to |
|-------|------------------------------|------------------|-----------------------|
| `hml` | ✅ yes | bucket suffix (`-hml`), deploy path (`{ENV}`), ODCS `servers.environment` | `uat`, `homolog` → `hml` |
| `prod` | ✅ yes | *no* bucket suffix; ODCS `servers.environment` | `production`, `prd` → `prod` |
| `dev` | ❌ no (local only) | skill/template validator default, CLI `--env=dev` for local runs, `answers.json` `env_default` | *(not mapped — kept as `dev` for local workflows; mapped to `hml` only when writing to an AWS resource name)* |

The bucket suffix follows `-hml` in hml and is **empty** in prod — e.g. `m7-us-east-1-context-hml` vs `m7-us-east-1-context` (no `-prod`). See [bucket-and-path-conventions.md](../patterns/bucket-and-path-conventions.md).

### `dev` as a Local/Development Environment

`dev` is the accepted default for **local developer workflows**:

- Skill validators (`etl-scaffolding`, `data-contracts-builder`) accept `dev` as a valid value for `env_default` / CLI `--env` flag.
- Template CLIs (`glue-etl`, `emr-spark`, `lambda`, `glue-python-shell`) default to `--env=dev` so a developer can run the job against local Spark / MinIO / LocalStack without touching AWS.
- `answers.json` (the payload `build-agent` passes to `etl-scaffolding`) uses `env_default: dev` unless the DESIGN explicitly requests `hml` or `prod`.

`dev` **never** appears in:

- AWS bucket names (`m7-us-east-1-{layer}{-hml}` only — no `-dev` suffix exists).
- Glue database names (`m7_dl_{layer}_{domain}` — no `_dev` suffix).
- Deploy paths emitted to S3 (`{ENV}` is always `hml` or `prod`).
- ODCS `servers.environment` (always `hml` or `prod`).

When a job configured for `env=dev` needs to read/write an AWS resource, the skill/template maps `dev → hml` at the boundary (typically by pointing the `-hml` bucket). This keeps local runs safe (hml is the only cloud target a developer touches from their workstation) and preserves the "only `hml` / `prod` in resource names" invariant.

## Deterministic Derivation

Skills must **not** ask the user for `job_name` or `lib_name` independently — they are derived from `project_name`:

```python
project_name = "m7-ds-inventario-veiculos"          # user input
job_name = project_name.replace("-", "_")           # m7_ds_inventario_veiculos
lib_name = f"{job_name}_lib"                        # m7_ds_inventario_veiculos_lib
```

Similarly, `table_name_kebab` is derived from `table_name` and never asked separately:

```python
table_name = "vehicle_telemetry_daily"              # user input (snake_case)
table_name_kebab = table_name.replace("_", "-")     # vehicle-telemetry-daily
```

For `database_name`, the skill **suggests** `m7_dl_{layer}_{domain}` but accepts any valid snake_case name (legacy databases don't always follow the pattern; preserve what's in the DDL).

## Email Default (`@localiza.com`)

Every user-provided email in ODCS team fields, author fields, or support channels defaults to the `@localiza.com` domain:

| Field | Shape | Example |
|-------|-------|---------|
| `author_email` (etl-scaffolding) | `<user>@localiza.com` | `fulana.silva@localiza.com` |
| `businessOwner` / `technicalOwner` (ODCS) | `"Nome Sobrenome <user@localiza.com>"` | `"Maria Silva <maria.silva@localiza.com>"` |
| Support channel URLs | `mailto:<alias>@localiza.com` | `mailto:data-contract-support@localiza.com` |

Other domains (e.g. `@localiza.com.br`, external contractors) are **accepted with a warning**, never rejected — the skill prints a light nudge and moves on.

## Common Mistakes

### Wrong — Writing a Legacy Env to a Resource Name

```yaml
servers:
  - environment: uat                          # not canonical
    location: s3://m7-us-east-1-context-dev   # "-dev" suffix doesn't exist
```

### Correct — Map to `hml`

```yaml
servers:
  - environment: hml
    location: s3://m7-us-east-1-context-hml
```

### Wrong — Asking the User for `job_name`

> ❌ *"What should the job name be?"* (when `project_name` is already known)

### Correct — Derive and Confirm

> ✅ `job_name` derived from `project_name`: `m7_ds_inventario_veiculos`. Confirma?

### Wrong — Prefixing the Table with the Layer

```python
table_name = "semantic_vehicle_telemetry_daily"     # layer in table name
```

### Correct — Layer Lives in the Database

```python
database_name = "m7_dl_semantic_ds"
table_name    = "vehicle_telemetry_daily"
```

### Wrong — Suffix in Prod

```text
m7-us-east-1-context-prod        ← no "-prod" suffix exists
```

### Correct — Prod Has No Suffix

```text
m7-us-east-1-context
```

## Related

- [concepts/layer-naming.md](layer-naming.md) — how `{layer}` is resolved into canonical form before being plugged into any name here
- [concepts/domain-codes.md](domain-codes.md) — valid values for `{domain}` in `database_name`
- [concepts/audit-columns.md](audit-columns.md) — the `dl_*` columns that every table carries regardless of env or name
- [patterns/bucket-and-path-conventions.md](../patterns/bucket-and-path-conventions.md) — how `{env}` and `{layer}` combine into bucket and deploy paths
- [patterns/squad-and-ownership.md](../patterns/squad-and-ownership.md) — owner email and `team.name` rules
