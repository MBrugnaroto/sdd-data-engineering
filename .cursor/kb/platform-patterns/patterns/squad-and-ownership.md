# Squad and Ownership (squad path, `team.name`, business/technical owners)

> **Purpose**: Define how the Localiza squad path (`ll/ds/sp/hal`) is represented across skills, why `team.name` must be a **single segment** (never the full path), and the canonical `"Nome <email>"` format for `businessOwner` and `technicalOwner` in ODCS contracts.
> **MCP Validated**: 2026-04-20

## When to Use

- Filling `team` in an ODCS contract (`data-contracts-builder` skill)
- Deriving S3 paths that include the squad (`s3://.../{squad}/{table}`) in `etl-scaffolding` and contract servers
- Reviewing a contract or scaffold PR and verifying `team.name`, `businessOwner`, `technicalOwner` follow the canonical shape

## The Three Artifacts

The squad shows up in **three** places, and each place has a different shape. Do not conflate them.

| Artifact                        | Shape                                | Example                               | Persisted in contract? |
|---------------------------------|--------------------------------------|---------------------------------------|------------------------|
| Squad **path**                  | `/`-separated string of domain codes | `ll/ds/sp/hal`                        | **No** — internal only |
| `team.name`                     | **One** segment of the path          | `hal`                                 | Yes                    |
| `businessOwner` / `technicalOwner` | `"Nome Sobrenome <email@localiza.com>"` | `"Maria Silva <maria.silva@localiza.com>"` | Yes (in `team.customProperties`) |

Segments of the path are the domain codes documented in [concepts/domain-codes.md](../concepts/domain-codes.md) (`ll`, `ds`, `sp`, `hal`, `cs`, `op`, `sc`, `it`, plus new codes after confirmation).

## Squad Path — Internal Input, Not a Contract Field

The squad path is a **hierarchical `/`-separated string** that goes from the organization down to the owning team:

```text
ll / ds / sp / hal
│    │    │    └── team         (Hardware Abstract Layer)
│    │    └────── sub-department (Special Projects)
│    └─────────── department    (IoT Data Stream)
└──────────────── organization  (Localiza)
```

Rules:

- The separator is **always `/`**. Hyphen (`ll-ds-sp-hal`) and space (`"ll ds sp hal"`) are invalid.
- Depth is **not fixed** — 2, 3, or 4 segments are all acceptable. The skill accepts any valid path and asks the user if in doubt.
- The path is consumed by skills for two things:
  1. **Deriving S3 paths** for contract `servers` and ETL deploy locations — e.g. `s3://m7-us-east-1-context-hml/ll/ds/sp/hal/vehicle_telemetry_daily/` (see [patterns/bucket-and-path-conventions.md](bucket-and-path-conventions.md)).
  2. **Suggesting `team.name` options** — each segment of the path is offered as a candidate when the skill asks the user "quem é o dono?".
- The path is **never** written to the ODCS contract — not as a top-level field, not inside `customProperties`, not in `tags`. If you need to trace a contract back to its squad path, do it via the S3 server location.

## `team.name` — Always a Single Segment

ODCS `team.name` receives **one** segment of the squad path — the code that identifies the actual owner of the dataset. Which segment is correct depends on the dataset, not on the path's structure; the skill **always asks** the user and offers each segment of the path as an option plus "outro".

### Valid

```yaml
team:
  name: hal        # Hardware Abstract Layer owns this telemetry dataset
---
team:
  name: ds         # IoT Data Stream owns this streaming ingestion dataset
---
team:
  name: ll         # Organization-wide reference dataset
```

### Invalid — Never Emit These

```yaml
team:
  name: ll/ds/sp/hal        # ❌ full path with separators
---
team:
  name: ll-ds-sp-hal        # ❌ hyphen instead of /
---
team:
  name: "ll ds sp hal"      # ❌ space-separated
---
team:
  name: "Hardware Abstract Layer"  # ❌ human-readable name; use the code
```

### Why a Single Segment

- `team.name` must be **queryable** — joining Glue/Athena metadata, CI rules, or dashboards by team only works when the value is a short stable code (`hal`), not a variable-length path.
- The full path already lives implicitly in the S3 location of the contract's `servers`; duplicating it in `team.name` creates two sources of truth that drift.
- Ownership at the dataset level is **single-tenant** — exactly one squad owns the data. A path suggests a hierarchy; one segment asserts a decision.

## `businessOwner` and `technicalOwner` — Format and Placement

Both fields are **mandatory** in the Localiza convention and live inside `team.customProperties`, not `team.members`. They represent singular, non-negotiable roles (as opposed to `members`, which is an open cast of collaborators — see [.cursor/skills/data-contracts-builder/references/team.md](../../../skills/data-contracts-builder/references/team.md)).

```yaml
team:
  name: hal
  description: "Squad HAL — responsável pelos dados de telemetria embarcada."
  customProperties:
    - property: businessOwner
      value: "Maria Silva <maria.silva@localiza.com>"
      description: "Responsável de negócio pelo dataset."
    - property: technicalOwner
      value: "João Souza <joao.souza@localiza.com>"
      description: "Responsável técnico pelo dataset."
```

### The `"Nome <email>"` Shape

`value` is a **single string** with two parts:

| Part | Rule | Example |
|------|------|---------|
| Nome  | Full name (first + last, título casing) | `Maria Silva` |
| Separador | One space, then `<email>` enclosed in angle brackets | ` <` / `>` |
| Email | Default domain `@localiza.com` (see [env-and-naming.md](../concepts/env-and-naming.md)) | `maria.silva@localiza.com` |

Regex that matches valid values:

```text
^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]+ <[^@\s]+@[^\s>]+>$
```

- Email domain defaults to `@localiza.com`. Other domains (e.g. contractors, `@localiza.com.br`) are accepted **with a warning**, not rejected.
- If the user supplies only a name or only an email, the skill asks for the missing half before writing.
- If the same person is named for both roles, require an explicit confirmation — this is legal but uncommon and worth a double-check.

### Responsibilities (so the skill asks the right question)

| Role | Responds for | Paged when |
|------|--------------|------------|
| `businessOwner` | meaning, business definition, semantic rules — "o que é uma linha desta tabela" | the definition of a column changes, a new business rule must be added |
| `technicalOwner` | pipeline, SLA, quality, infra — execução técnica | the pipeline fails, SLA is breached, data-quality check regresses |

They are **different people** in most teams. Do not collapse them silently.

### Common Mistakes

#### Wrong — Owners Inside `team.members`

```yaml
team:
  name: hal
  members:
    - username: maria.silva@localiza.com
      role: Business Owner                 # ❌ not the Localiza shape
    - username: joao.souza@localiza.com
      role: Technical Owner                # ❌ not the Localiza shape
```

#### Correct — Owners in `customProperties`

```yaml
team:
  name: hal
  customProperties:
    - property: businessOwner
      value: "Maria Silva <maria.silva@localiza.com>"
    - property: technicalOwner
      value: "João Souza <joao.souza@localiza.com>"
```

#### Wrong — Email-only Value

```yaml
- property: businessOwner
  value: "maria.silva@localiza.com"        # ❌ missing "Nome <...>"
```

#### Correct — `Nome <email>`

```yaml
- property: businessOwner
  value: "Maria Silva <maria.silva@localiza.com>"
```

#### Wrong — Full Squad Path in `team.name`

```yaml
team:
  name: ll/ds/sp/hal                       # ❌ never persisted as a path
```

#### Correct — One Segment

```yaml
team:
  name: hal
```

## Interaction Flow (for skills)

1. **Ask for the squad path** (`/`-separated domain codes, e.g. `ll/ds/sp/hal`).
2. **Offer each segment as an option** for `team.name`, plus "outro". One segment only.
3. **Ask for `businessOwner`** in the `"Nome <email>"` shape (ask for the missing half if needed).
4. **Ask for `technicalOwner`** the same way. If identical to `businessOwner`, require explicit confirmation.
5. **Derive S3 paths** in `servers` from the full path (`s3://.../{squad}/{table}`). The path is not written anywhere else.

## See Also

- [concepts/domain-codes.md](../concepts/domain-codes.md) — what each squad segment means (`ll`, `ds`, `sp`, `hal`, ...)
- [concepts/env-and-naming.md](../concepts/env-and-naming.md) — `@localiza.com` email default and naming conventions
- [patterns/bucket-and-path-conventions.md](bucket-and-path-conventions.md) — how the squad path becomes an S3 path
- [.cursor/skills/data-contracts-builder/references/team.md](../../../skills/data-contracts-builder/references/team.md) — ODCS `team` object shape and member rules
- [.cursor/skills/data-contracts-builder/references/localiza-conventions.md](../../../skills/data-contracts-builder/references/localiza-conventions.md) — skill-side defaults and the `answers.json` schema
