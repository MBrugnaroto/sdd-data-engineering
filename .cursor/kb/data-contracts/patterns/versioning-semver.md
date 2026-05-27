# Versioning — Semver Rules for Contract Evolution

> **Purpose**: Canonical MAJOR/MINOR/PATCH rules for ODCS contracts, plus invariants for the `id` (UUID v5) and `contractCreatedTs` across updates.
> **MCP Validated**: 2026-04-21

## When to Use

- Updating an existing contract — deciding which part of `version` to bump
- Reviewing a PR that changes an `*.odcs.yaml` to validate the bump matches the diff
- Migrating a legacy contract (v2 team-array shape, missing `customProperties`, etc.)
- Answering "do I need to bump?" when only `description` or `contractUpdatedTs` changed

## Implementation

### Bump Decision Table

| Change in the diff | Bump |
|--------------------|------|
| Remove a property (column) | **MAJOR** |
| Change `logicalType` of an existing property | **MAJOR** |
| Change PK (add/remove a PK column; reorder PK positions) | **MAJOR** |
| Change partitioning of an existing property | **MAJOR** |
| Change `status` from `active` to `deprecated` or `retired` | **MAJOR** |
| Tighten a quality rule (`mustBe: 0` → stricter pattern; narrower range) | **MAJOR** |
| Add a new property (column) | **MINOR** |
| Add a new `slaProperty` | **MINOR** |
| Add a new `quality[]` rule | **MINOR** |
| Add a new `server` | **MINOR** |
| Add a new `support` channel | **MINOR** |
| Loosen a quality rule (wider range) | **MINOR** |
| Change `description` / `description.purpose` / `description.limitations` | **PATCH** |
| Change `tags[]` | **PATCH** |
| Change `physicalType` (compatible change only — e.g., `VARCHAR(50)` → `VARCHAR(100)`) | **PATCH** |
| Change `customProperties` (other than `contractUpdatedTs`) | **PATCH** |
| Change only `contractUpdatedTs` | **NO BUMP** (it always changes; does not trigger version change by itself) |

### What Never Changes on Update

| Field | Rule |
|-------|------|
| `id` | Immutable. Regenerated deterministically from `{tenant}/{domain}/{dataProduct}/{name}` — must hash to the same UUID v5. |
| `contractCreatedTs` | Immutable. If the source contract was missing it, use the file's creation date. **Never overwrite** with "now". |
| `apiVersion` | Constant `v3.1.0`. |
| `kind` | Constant `DataContract`. |

Updating `name`, `domain`, or `dataProduct` changes the derived `id` — that is a **new contract**, not an update. The old one should be set to `deprecated` with a `endOfSupport` date.

### Deterministic `id` (UUID v5)

```python
import uuid

NAMESPACE = uuid.UUID("6b3f5e20-4c9a-5a7d-9f2e-8b1d3c4f5a6b")  # fixed; never change
key = f"{tenant or '_'}/{domain}/{dataProduct}/{name}"
contract_id = uuid.uuid5(NAMESPACE, key)
```

The `NAMESPACE` is locked in `scripts/id_generator.py`. Changing it invalidates every existing `id` — do not.

### Status Transitions Bump (see [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md))

| Transition | Bump |
|------------|------|
| `proposed` → `draft` | PATCH (or `0.x.y` → `1.0.0-rc.1`) |
| `draft` → `active` | MINOR from last draft (typical) or MAJOR if breaking stabilization |
| `active` → `deprecated` | MAJOR (deprecation is a signal to consumers) |
| `deprecated` → `retired` | Usually no bump (no schema change between) |

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Initial `version` (new contract) | `1.0.0` | Not `0.x.y` unless `status: proposed` |
| `id` namespace | `6b3f5e20-4c9a-5a7d-9f2e-8b1d3c4f5a6b` | Hardcoded; never change |
| `contractCreatedTs` on update | Preserve original | Fallback: file `mtime` if missing |
| `contractUpdatedTs` | "now" in UTC ISO 8601 | Updated on **every** regeneration |

## Example Usage

### Scenario A — New column added

Before: `version: 1.2.0`, schema has 10 properties.
After: schema has 11 properties (added `last_maintenance_date`).

→ Bump: **MINOR**. New version: `1.3.0`.

### Scenario B — Dropped deprecated column

Before: `version: 1.3.0`, schema has 11 properties.
After: schema has 10 properties (`vin_legacy` removed).

→ Bump: **MAJOR**. New version: `2.0.0`.

### Scenario C — Only `description.purpose` fixed a typo

Before: `version: 1.3.0`.
After: same schema, typo fixed in purpose.

→ Bump: **PATCH**. New version: `1.3.1`.

### Scenario D — Regenerated but nothing changed

Before: `version: 1.3.1`.
After: identical YAML except `contractUpdatedTs`.

→ **No bump**. `version` stays `1.3.1`; only `contractUpdatedTs` moves.

### Scenario E — Retiring the contract

Before: `version: 2.0.0`, `status: active`.
After: `status: deprecated`, same schema, `endOfSupport` added in SLA.

→ Bump: **MAJOR**. New version: `3.0.0`.

## See Also

- [authoring-checklist.md](authoring-checklist.md) — required fields for any version
- [contract-to-enforcement.md](contract-to-enforcement.md) — enforcement re-generation after a bump
- [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md) — status transitions and their bump expectations
- [../concepts/odcs-overview.md](../concepts/odcs-overview.md) — where `version` and `id` fit in the spec
