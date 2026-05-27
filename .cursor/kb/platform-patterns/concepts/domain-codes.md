# Domain Codes (ll, ds, sp, hal, cs, op, sc, it)

> **Purpose**: Canonical two/three-letter squad/domain codes used across `database_name`, `team.name`, squad paths, and — optionally — the ODCS `domain` field. Defines the base list, the historical `hw → hal` migration, and the rule that the list is **open** (new codes are accepted after confirmation).
> **Confidence**: 0.95
> **MCP Validated**: 2026-04-20

## Overview

Localiza organizes data ownership around short **domain codes** — `ll`, `ds`, `sp`, `hal`, `cs`, `op`, `sc`, `it`. These codes surface in three distinct places, and each place uses them slightly differently:

1. **`database_name`** — always a code, plugged into the suggested pattern `m7_dl_{layer}_{domain}` (e.g. `m7_dl_context_hal`).
2. **Squad path** — a hierarchical `/`-separated string of codes (e.g. `ll/ds/sp/hal`), used internally by skills to derive S3 paths and suggest `team.name`. **Not** persisted in contracts.
3. **ODCS `domain` field** — **editorial choice**: either the code (`hal`) or a human-readable business name (`Hardware Abstract Layer`, `Telemetria`, `Frota`). The user decides; the skill never auto-fills this field.

The list below is the **base set in use today**, not a closed enum. New codes are accepted after an explicit confirmation prompt.

## The Base List

| Code  | Meaning                   |
|-------|---------------------------|
| `ll`  | Localiza (organization)   |
| `ds`  | IoT Data Stream           |
| `sp`  | Special Projects          |
| `hal` | Hardware Abstract Layer   |
| `cs`  | Customer Success          |
| `op`  | Operation                 |
| `sc`  | Service Core              |
| `it`  | IoT Edge                  |

> Reference: [.cursor/skills/data-contracts-builder/references/team.md](../../../skills/data-contracts-builder/references/team.md) and [.cursor/skills/data-contracts-builder/references/localiza-conventions.md](../../../skills/data-contracts-builder/references/localiza-conventions.md).

## Historical Code: `hw` → `hal`

Older contracts and databases may use `hw` (Hardware). That code was **consolidated into `hal`** (Hardware Abstract Layer) — same area of ownership, new name. Rules:

- **New artifacts** (contracts, jobs, databases): always use `hal`.
- **Legacy contracts** with `hw` remain valid. When updating them, **suggest migrating** to `hal` but do not force the change.
- **Legacy databases** named `m7_dl_*_hw` stay as they are (database names don't get renamed casually); the contract that describes them can still use `hal` in its `domain` field if the team prefers the updated code.

## Open List — New Codes Are Accepted

The table above is a **starting point**, not a validator. When a user provides a code outside the list:

1. **Do not reject it.**
2. Ask for confirmation: *"Domínio `xyz` não está na lista base (ll, ds, sp, hal, cs, op, sc, it). É um domínio novo? Confirma?"*
3. Once confirmed, use it normally in `database_name`, squad path, and `domain`.

The skill `data-contracts-builder` implements this via `AskQuestion` with the base codes **plus** an "outro (digite)" option.

## How to Use — `database_name` vs ODCS `domain`

These two fields use domain codes **differently**. Keep them straight:

### `database_name` — Always the Code

Pattern: `m7_dl_{layer}_{domain}` (see [env-and-naming.md](env-and-naming.md)).

| `{layer}`   | `{domain}` | `database_name`         |
|-------------|------------|-------------------------|
| `raw`       | `ds`       | `m7_dl_raw_ds`          |
| `context`   | `hal`      | `m7_dl_context_hal`     |
| `semantic`  | `op`       | `m7_dl_semantic_op`     |
| `semantic`  | `ll`       | `m7_dl_semantic_ll`     |

The short code is **mandatory** here — a Glue database named `m7_dl_context_Hardware Abstract Layer` is not valid. If the legacy database doesn't follow this pattern at all, preserve the DDL value (see [env-and-naming.md](env-and-naming.md)).

### ODCS `domain` — Editorial Choice

The ODCS `domain` field accepts:

- **The code** (`hal`, `ds`, `ll`) — best for consistency with `database_name`.
- **A business-readable name** (`Hardware Abstract Layer`, `Telemetria`, `Frota`) — best for contract legibility.

```yaml
# Both are valid; the skill asks the user which to use
domain: hal                        # code — consistent with m7_dl_context_hal
domain: Hardware Abstract Layer    # business name — more legible
```

The skill **always asks**; it never derives the ODCS `domain` automatically from `database_name` or from the last segment of the squad path (it only *suggests* the last segment as a starting hypothesis).

### `team.name` — One Segment, Not a Path

`team.name` is also a single domain code (e.g. `hal`), never a path. See [patterns/squad-and-ownership.md](../patterns/squad-and-ownership.md) for the full rule; the short version is:

```yaml
team:
  name: hal    # ✅ one segment
  # name: ll/ds/sp/hal   ❌ never the full path
```

## Common Mistakes

### Wrong — Treating the List as Closed

> ❌ *"Domain `xyz` is not valid. Use one of: ll, ds, sp, hal, cs, op, sc, it."*

### Correct — Accept and Confirm

> ✅ *"`xyz` não está na lista base — é um domínio novo? Confirma antes de eu gravar?"*

### Wrong — Deriving ODCS `domain` from the Database

```yaml
# User said domain = "Hardware Abstract Layer" but the skill overwrote it
database_name: m7_dl_context_hal
domain: hal                  # ❌ overwritten from database_name
```

### Correct — Ask the User Separately

```yaml
database_name: m7_dl_context_hal
domain: Hardware Abstract Layer   # ✅ user's editorial choice
```

### Wrong — Using `hw` in a New Contract

```yaml
domain: hw                   # ❌ deprecated code
database_name: m7_dl_context_hw
```

### Correct — Use `hal`

```yaml
domain: hal
database_name: m7_dl_context_hal
```

### Wrong — Full Path as a Code

```yaml
team:
  name: ll/ds/sp/hal        # ❌ path, not a single code
```

## Related

- [concepts/env-and-naming.md](env-and-naming.md) — where `{domain}` plugs into `database_name` and the broader naming system
- [patterns/squad-and-ownership.md](../patterns/squad-and-ownership.md) — how one code becomes `team.name` and how the squad path is used
- [.cursor/skills/data-contracts-builder/references/localiza-conventions.md](../../../skills/data-contracts-builder/references/localiza-conventions.md) — skill-side implementation of the "open list + confirm" rule
- [.cursor/skills/data-contracts-builder/references/team.md](../../../skills/data-contracts-builder/references/team.md) — ODCS `team` object and the one-segment rule
