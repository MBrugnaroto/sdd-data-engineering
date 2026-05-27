# Authoring Checklist — Required Fields + Localiza Lint

> **Purpose**: A one-screen checklist of every field a valid ODCS contract must have (spec minimums + Localiza-specific lint). Use this to audit a contract before setting `status: active`.
> **MCP Validated**: 2026-04-21

## When to Use

- Before promoting a contract from `draft` → `active`
- When generating a contract via the [data-contracts-builder skill](../../../skills/data-contracts-builder/SKILL.md)
- During PR review of a new or updated `*.odcs.yaml`
- When `validate.py --localiza` surfaces a lint error and you need the canonical explanation

## Implementation

A Localiza contract is valid iff **every** row below is satisfied.

### Fundamentals (top level)

| Field | Required | Value |
|-------|----------|-------|
| `apiVersion` | Yes | `v3.1.0` exactly |
| `kind` | Yes | `DataContract` exactly |
| `id` | Yes | UUID v5 deterministic (see [versioning-semver.md](versioning-semver.md)) |
| `name` | Yes | `{database_name}_{table_name}_v1` |
| `version` | Yes | Valid semver |
| `status` | Yes | `proposed` / `draft` / `active` / `deprecated` / `retired` |
| `domain` | Yes | Asked from the user — never derived silently |
| `dataProduct` | Yes | `{database_name}.{table_name}` |
| `description.purpose` | Yes | 1–2 sentences |
| `tenant`, `tags`, `description.limitations`, `description.usage` | Optional | — |

### Schema (≥1 object with ≥1 property)

Every **object**:

| Field | Required |
|-------|----------|
| `id`, `name`, `logicalType`, `physicalType`, `description`, `dataGranularityDescription` | Yes |

Every **property**:

| Field | Required |
|-------|----------|
| `id`, `name`, `logicalType`, `physicalType`, `description` | Yes |
| `required` | Default `false` |
| `primaryKey`, `primaryKeyPosition` | Yes for PK columns |
| `partitioned`, `partitionKeyPosition` | Yes for partition columns |

### Support (≥1 channel)

Every entry needs `channel`, `tool` (`teams` / `email` / `slack` / `ticket` / …), and `description`. The Localiza default block:

```yaml
support:
  - id: general_support
    channel: data-contract-support
    tool: teams
    description: "Canal de dúvidas gerais de Data Contracts"
    scope: interactive
```

### Team (single object, v3.1 shape)

| Field | Required | Notes |
|-------|----------|-------|
| `name` | Yes | **One** segment of the squad path (`hal`, not `ll/ds/sp/hal`). See [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md) |
| `description` | Yes | — |
| `customProperties[].businessOwner` | Yes | Format: `"Nome Completo <email@localiza.com>"` |
| `customProperties[].technicalOwner` | Yes | Format: `"Nome Completo <email@localiza.com>"` |
| `members` | No | Only include if the user named specific people |

### SLA (≥1 property)

See [../concepts/sla-section.md](../concepts/sla-section.md). Minimum suggestion when the table has `dl_updated_at`:

```yaml
slaProperties:
  - id: main_frequency
    property: frequency
    value: 1
    unit: d
    element: <table>.dl_updated_at
  - id: main_latency
    property: latency
    value: 24
    unit: h
    element: <table>.dl_updated_at
```

### Custom Properties (exactly these three)

```yaml
customProperties:
  - property: contractCreatedTs
    value: "<ISO 8601 UTC>"         # immutable
  - property: contractUpdatedTs
    value: "<ISO 8601 UTC>"         # touched on every update
  - property: targetLayer
    value: <raw|context|semantic>   # see platform-patterns
```

Do **not** add `squad` to `customProperties` — ownership lives in `team.name` + owner `customProperties`.

### Optional (off by default)

| Section | Rule |
|---------|------|
| `servers[]` | Opt-in. When included, use 2 servers per canonical env (`hml` + `prod`). Pattern in [../../platform-patterns/patterns/bucket-and-path-conventions.md](../../platform-patterns/patterns/bucket-and-path-conventions.md). |
| `references[]` | Opt-in. Only include when the user asks for FK relationships. Prefer fully-qualified form in production. |
| `roles[]` | Opt-in. Only when access instructions are needed. |
| `price` | Opt-in. Only for datasets monetized externally. |
| `quality[]` | Recommended. See [../concepts/quality-section.md](../concepts/quality-section.md). |

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `apiVersion` | `v3.1.0` | Lock — no other value accepted |
| `kind` | `DataContract` | Lock — no other value accepted |
| `status` (new contract) | `draft` | Flipped to `active` on GA |
| `version` (new contract) | `1.0.0` | See [versioning-semver.md](versioning-semver.md) |
| Engine for `type: custom` | `greatExpectations` | Soda allowed with explicit `engine: soda` |

## Example Usage

```yaml
apiVersion: v3.1.0
kind: DataContract
id: d148eeb1-2780-5ab6-a688-47b67a6d4709
name: m7_dl_context_hal_inventario_veiculos_v1
version: 1.0.0
status: draft
domain: hal
dataProduct: m7_dl_context_hal.inventario_veiculos
description:
  purpose: "Inventário histórico de posição dos veículos."

schema:
  - id: inventario_veiculos_obj
    name: inventario_veiculos
    logicalType: object
    physicalType: table
    description: "..."
    dataGranularityDescription: "Um registro por veículo por dia."
    properties:
      - id: vehicle_id_prop
        name: vehicle_id
        logicalType: integer
        physicalType: int
        description: "ID único do veículo."
        primaryKey: true
        primaryKeyPosition: 1
        required: true

support:
  - channel: data-contract-support
    tool: teams
    description: "Canal de dúvidas gerais"

team:
  name: hal
  description: "Squad HAL"
  customProperties:
    - property: businessOwner
      value: "Fulano <fulano@localiza.com>"
    - property: technicalOwner
      value: "Beltrana <beltrana@localiza.com>"

slaProperties:
  - property: frequency
    value: 1
    unit: d

customProperties:
  - property: contractCreatedTs
    value: "2026-04-21T12:00:00Z"
  - property: contractUpdatedTs
    value: "2026-04-21T12:00:00Z"
  - property: targetLayer
    value: context
```

## See Also

- [versioning-semver.md](versioning-semver.md) — bump rules for contract evolution
- [contract-to-enforcement.md](contract-to-enforcement.md) — how enforcement consumes the contract
- [../concepts/odcs-overview.md](../concepts/odcs-overview.md) — spec-level context
- [../../platform-patterns/patterns/squad-and-ownership.md](../../platform-patterns/patterns/squad-and-ownership.md) — `team.name` rule
