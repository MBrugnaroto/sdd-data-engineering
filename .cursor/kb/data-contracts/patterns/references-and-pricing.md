# References & Pricing

> **Purpose**: Two small, opt-in ODCS sections bundled together. `references` expresses relationships (foreign keys, cross-contract links); `pricing` describes monetization fields. Both are rarely used internally but well-specified when needed.
> **MCP Validated**: 2026-04-21

Specs:
- https://bitol-io.github.io/open-data-contract-standard/v3.1.0/references/
- https://bitol-io.github.io/open-data-contract-standard/v3.1.0/pricing/

## When to Use

- **References**: the dataset points at another column (FK) within the same contract or in an external contract
- **Pricing**: the dataset is monetized externally (sold to partners or third parties)

Both sections are **opt-in** in Localiza. Default behavior: omit them.

## References — FK & Relationships

Relationships between properties, introduced in ODCS v3.1.0.

### Two Notations

**Fully qualified (recommended for production):** stable across renames, uses `id` + slash-separated path.

```text
schema/<obj-id>/properties/<prop-id>
schema/<obj-id>/properties/<prop-id>/properties/<nested-prop-id>
```

**Shorthand (foreign keys only):** uses `name` + dots.

```text
<obj-name>.<prop-name>
<obj-name>.<prop-name>.<nested-prop-name>
```

### Property-Level vs Schema-Level

**Property-level** (simpler; `from` is implicit):

```yaml
schema:
  - id: users_tbl
    name: users
    properties:
      - id: user_id_field
        name: user_id
        relationships:
          - to: accounts.owner_id        # shorthand
          # or
          - to: schema/accounts_tbl/properties/owner_id_field  # fully qualified
```

`from` must **not** be specified in property-level relationships.

**Schema-level** (requires explicit `from`):

```yaml
schema:
  - id: orders_tbl
    name: orders
    relationships:
      - from: orders.order_id
        to: customers.id
        type: foreignKey
```

### Composite Keys

`from` and `to` as same-length arrays:

```yaml
relationships:
  - type: foreignKey
    from:
      - order_items.order_id
      - order_items.product_id
    to:
      - product_inventory.order_id
      - product_inventory.product_id
```

### Fields of `relationships[]`

| Field | Required | Description |
|-------|----------|-------------|
| `to` | Yes | Target property |
| `from` | Context-dependent | Required at schema-level; **forbidden** at property-level |
| `type` | No | Defaults to `foreignKey` |
| `customProperties` | No | — |

### External Contract References

```yaml
- to: https://contracts.localiza.com/profiles-v1.yaml#/schema/profiles_tbl/properties/user_id
```

Or a local file:

```yaml
- to: ../shared/profiles.yaml#profiles.user_id
```

### Localiza Convention

Default **off**. Only add relationships when the user explicitly says "this dataset references column X in table Y". Prefer **shorthand** during development; switch to **fully qualified** notation for contracts that will hit production (stable against renames).

## Pricing

Monetization fields for datasets sold outside the company.

### Fields

| Field | Required | Description |
|-------|----------|-------------|
| `priceAmount` | No | Value per unit (number) |
| `priceCurrency` | No | `BRL`, `USD`, `EUR`, … |
| `priceUnit` | No | `megabyte`, `gigabyte`, `row`, `api-call`, … |

### Example

```yaml
price:
  priceAmount: 0.05
  priceCurrency: BRL
  priceUnit: gigabyte
```

### Localiza Convention

Default **off**. Add `price` only when the contract describes a **monetized external product**. Internal datasets omit this section entirely.

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `references.relationships[]` | absent | Opt-in per contract |
| `price` | absent | Opt-in per contract — external products only |
| Shorthand vs fully-qualified | shorthand | Promote to fully-qualified for production contracts |

## See Also

- [schema.md](schema.md) — schema objects that relationships point at
- [fundamentals.md](fundamentals.md) — `id` / `name` fields that anchor qualified references
- [custom-properties.md](custom-properties.md) — alternative place for opaque external metadata
