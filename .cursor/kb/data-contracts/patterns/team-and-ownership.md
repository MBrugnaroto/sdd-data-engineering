# Team and Ownership

> **Purpose**: How the `team` section (v3.1.0 object form) expresses accountability — `team.name` rules, `businessOwner` / `technicalOwner` in `customProperties`, optional `members[]`, and the related `roles[]` section for IAM access control.
> **MCP Validated**: 2026-04-21

Specs:
- https://bitol-io.github.io/open-data-contract-standard/v3.1.0/team/
- https://bitol-io.github.io/open-data-contract-standard/v3.1.0/roles/

## When to Use

- Filling in the `team` block for a new contract (always required in Localiza)
- Deciding whether a person belongs in `businessOwner`, `technicalOwner`, or `members[]`
- Adding the `roles[]` section for IAM-level access control (opt-in)
- Reviewing a contract that still uses the deprecated v2.x `team:` array form

## `team` Fields (Localiza convention)

| Field | Required by ODCS | Required by Localiza |
|-------|------------------|----------------------|
| `name` | No | **Yes** — exactly one segment of the squad path |
| `description` | No | **Yes** |
| `customProperties.businessOwner` | No | **Yes** |
| `customProperties.technicalOwner` | No | **Yes** |
| `id` | No | No |
| `members` | No | No (only if user names people explicitly) |
| `tags` | No | No |

## The `team.name` Rule — Single Segment

`team.name` holds **one** segment of the squad path, not the full path. The canonical rule, the domain-code list, and the rationale live in platform-patterns:

- [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md) — squad path format, 1-segment rule, valid / invalid examples
- [../../platform-patterns/concepts/domain-codes.md](../../platform-patterns/concepts/domain-codes.md) — code list (`ll`, `ds`, `sp`, `hal`, `cs`, `op`, `sc`, `it`), `hw → hal` migration, open-list confirmation rule

The full squad path (e.g., `ll/ds/sp/hal`) is **not** persisted in the contract — not as a field, not in `customProperties`, not in `tags`. It is only used as an intermediate input to (a) propose options for `team.name` and (b) compose the `servers.location` S3 path.

## Business Owner and Technical Owner (both mandatory)

Two roles every Localiza contract carries, one person each:

- **`businessOwner`** — accountable for the **meaning, business definitions, and semantic rules** of the dataset. Answers "what is a row of this table?"
- **`technicalOwner`** — accountable for **execution**: pipeline, SLA, quality, infrastructure. The on-call contact when the job breaks.

They live in `team.customProperties`, **not** in `team.members[]`, because they are single, required roles — not an open cast:

```yaml
team:
  name: hal
  description: "Squad HAL — telemetry dataset custodians."
  customProperties:
    - property: businessOwner
      value: "Fulano de Tal <fulano.tal@localiza.com>"
      description: "Business owner."
    - property: technicalOwner
      value: "Beltrana Silva <beltrana.silva@localiza.com>"
      description: "Technical owner."
```

**`value` format:** `"Full Name <email@localiza.com>"`. If the same person covers both roles, record them in both entries — but treat that as an exception worth flagging during review, not a default.

## `members[]` — Open Cast (optional)

`members[]` is an open list of collaborators, distinct from the mandatory owner pair. Localiza does **not** require it: the owner pair already captures accountability. Only include `members[]` when the contract explicitly calls out additional named contributors (e.g., "add the squad's Data Steward"). The default contract ships **without** `members[]`.

| Field | Required by ODCS | Description |
|-------|------------------|-------------|
| `username` | **Yes** | Email or username |
| `name` | No | Full name |
| `role` | No | Free text: `Owner`, `Data Scientist`, `Data Steward`, … |
| `description` | No | Responsibilities |
| `dateIn`, `dateOut` | No | ISO dates |
| `replacedByUsername` | No | Who replaced a member who left |

## Implementation — canonical `team` block

Default (no `members[]`):

```yaml
team:
  name: hal
  description: "Squad HAL — telemetry dataset custodians."
  customProperties:
    - property: businessOwner
      value: "Fulano de Tal <fulano.tal@localiza.com>"
      description: "Business owner."
    - property: technicalOwner
      value: "Beltrana Silva <beltrana.silva@localiza.com>"
      description: "Technical owner."
```

Extended (user named a Data Steward):

```yaml
  members:
    - username: fulana.steward@localiza.com
      name: "Fulana Steward"
      role: Data Steward
```

## `roles[]` — IAM Access (opt-in)

Separate top-level section describing IAM roles that consumers can request to read or write the dataset. **Default off** in Localiza — only add when the squad has governed roles that consumers must explicitly use (otherwise omit and rely on default access).

| Field | Required | Description |
|-------|----------|-------------|
| `role` | Yes | IAM role name |
| `id` | No | UUID |
| `description` | No | Explanation of the role |
| `access` | No | `read`, `write`, `admin`, … |
| `firstLevelApprovers` | No | Name(s) of first-level approver |
| `secondLevelApprovers` | No | Name(s) of second-level approver |
| `customProperties` | No | — |

### Example

```yaml
roles:
  - id: glue_read_hal
    role: glue_read_m7_dl_context_hal
    access: read
    description: "Read access via Athena / Glue to m7_dl_context_hal"
    firstLevelApprovers: "Tech Lead squad hal"
    secondLevelApprovers: "Diretor DS"

  - id: glue_write_hal
    role: glue_write_m7_dl_context_hal
    access: write
    description: "Write access for squad hal jobs"
    firstLevelApprovers: "Tech Lead squad hal"
    secondLevelApprovers: "DPO"
```

## Deprecated v2.x Form (do not use)

```yaml
# ❌ Old array form — do not emit
team:
  - username: ceastwood
    role: Data Scientist
    dateIn: 2022-08-02
```

Always emit the **object** form. When updating a legacy contract stored in the array form, convert silently to the object form during regeneration.

## See Also

- [fundamentals.md](fundamentals.md) — top-level `domain` that pairs with `team.name`
- [support.md](support.md) — channels the team publishes for consumers
- [custom-properties.md](custom-properties.md) — why `squad` is *not* persisted here
- [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md) — squad path rules
- [../../platform-patterns/concepts/domain-codes.md](../../platform-patterns/concepts/domain-codes.md) — domain code list
