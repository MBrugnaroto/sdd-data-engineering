# Custom Properties

> **Purpose**: The `customProperties[]` block — conventions for local extensions to the ODCS spec. The three Localiza-required properties (`contractCreatedTs`, `contractUpdatedTs`, `targetLayer`), why `squad` is **not** persisted here, semver implications of changes, and immutability rules during updates.
> **MCP Validated**: 2026-04-21

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/custom-other-properties/

## When to Use

- Adding Localiza-specific metadata the ODCS spec does not cover
- Choosing between `customProperties[]`, `tags`, and schema-level fields
- Deciding which property bumps which semver level
- Preserving immutable fields during contract updates

## Fields of `customProperties[]`

| Field | Required | Description |
|-------|----------|-------------|
| `property` | Yes | Key name (camelCase) |
| `value` | Yes | Value (any type) |
| `description` | No | Human-readable description |
| `id` | No | — |

## The Three Required Localiza Properties

Every Localiza contract carries exactly these three — no more, no less — in the default path:

```yaml
customProperties:
  - property: contractCreatedTs
    value: "2024-01-15T14:30:00Z"
    description: "UTC timestamp of contract creation (immutable)."

  - property: contractUpdatedTs
    value: "2024-03-10T09:15:22Z"
    description: "UTC timestamp of the most recent update."

  - property: targetLayer
    value: context
    description: "Target Data Lake layer (raw / context / semantic)."
```

## Why `squad` Is Not Here

Earlier versions of the Localiza convention also added `property: squad` with the full path (e.g., `ll/ds/sp/hal`). It was removed because ownership is already expressed more precisely in two places:

- `team.name` — the **segment** of the squad that owns the dataset (e.g., `hal`).
- `team.customProperties.businessOwner` / `technicalOwner` — the accountable humans.

The full squad path is used only as **input** to the generator (to propose `team.name` options and compose the `servers.location` S3 path), never as a persisted field. This avoids duplication and drift when the org structure changes. See [team-and-ownership.md](team-and-ownership.md).

## Why Both Timestamps Live Inside `customProperties`

ODCS v3.1.0 recognizes `contractCreatedTs` as a top-level "other property", but Localiza keeps **both** timestamps inside `customProperties[]` because:

1. `contractUpdatedTs` is a **Localiza extension** that does not exist in ODCS — grouping it with `contractCreatedTs` keeps the two paired.
2. One consistent lookup path for every local metadata probe (`customProperties[?property=='x']`).
3. Avoids confusion between "ODCS root other property" and "Localiza extension".

## Additional Properties (allowed, not required)

```yaml
  - property: cdcStrategy
    value: full_snapshot    # or incremental, scd2, etc.
  - property: refreshSchedule
    value: "0 2 * * *"
  - property: piiPresent
    value: false
  - property: dataOwner
    value: fulano.de.tal@localiza.com
```

Use `camelCase` for the `property` name (same convention as standard ODCS properties).

## Implementation — canonical default block

```yaml
customProperties:
  - property: contractCreatedTs
    value: "2024-01-15T14:30:00Z"
    description: "UTC timestamp of contract creation (immutable)."

  - property: contractUpdatedTs
    value: "2024-03-10T09:15:22Z"
    description: "UTC timestamp of the most recent update."

  - property: targetLayer
    value: context
    description: "Target Data Lake layer (raw / context / semantic)."
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Property name convention | camelCase | Matches standard ODCS properties |
| Minimum entries | 3 (`contractCreatedTs`, `contractUpdatedTs`, `targetLayer`) | Every Localiza contract |
| `squad` | **absent** | Never persisted — derived fields only |

## Semver Bump Rules

- Changes in `customProperties[]` are **PATCH** by default.
- `contractUpdatedTs` **always** changes on each update and **by itself does not** count as a bump — the bump is driven by the other changes that triggered the regeneration.
- `contractCreatedTs` is **immutable**:
  - Update path: preserve the original value from the existing contract.
  - Legacy contract missing it: use the file-system creation date as best-effort recovery, then lock it.

See [versioning-semver.md](versioning-semver.md) for the full bump matrix.

## Common Mistakes

### Wrong — persisting the full squad path

```yaml
  - property: squad
    value: ll/ds/sp/hal         # ❌ duplicates team.name + org-structure drift
```

### Correct — squad lives in `team.name`

```yaml
team:
  name: hal
customProperties:
  - property: contractCreatedTs
    value: "2024-01-15T14:30:00Z"
```

### Wrong — mutating `contractCreatedTs` on update

```yaml
  - property: contractCreatedTs
    value: "2025-04-21T12:00:00Z"   # ❌ must be the original creation timestamp
```

### Correct — preserve original; only `contractUpdatedTs` moves

```yaml
  - property: contractCreatedTs
    value: "2024-01-15T14:30:00Z"   # original
  - property: contractUpdatedTs
    value: "2025-04-21T12:00:00Z"   # updated now
```

## See Also

- [team-and-ownership.md](team-and-ownership.md) — why `squad` lives in `team.name`, not here
- [versioning-semver.md](versioning-semver.md) — PATCH / MINOR / MAJOR bump rules
- [fundamentals.md](fundamentals.md) — top-level fields vs customProperties
- [../concepts/contract-lifecycle.md](../concepts/contract-lifecycle.md) — how timestamps relate to lifecycle transitions
