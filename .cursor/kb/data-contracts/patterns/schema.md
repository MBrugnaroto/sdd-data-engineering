# Schema Section

> **Purpose**: `schema[]` structure in ODCS v3.1.0 — objects, properties, elements; SQL→`logicalType` mapping; `logicalTypeOptions` vocabulary for strings, numbers, dates, arrays, objects.
> **MCP Validated**: 2026-04-21

Spec: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/schema/

## When to Use

- Authoring the `schema[]` block for a new contract
- Migrating an Iceberg / Hive DDL to ODCS logical types
- Declaring primary keys, partition columns, and nested structures
- Enriching a column with pattern, range, format, or example metadata

## Three Concepts

- **Object** — a structured container (table, document, topic).
- **Property** — an attribute within an object (column, field).
- **Element** — generic term covering both.

## Fields Applicable to Every Element

| Field | Required by ODCS | Required by Localiza |
|-------|------------------|----------------------|
| `id` | No | **Yes** (stable identifier for references) |
| `name` | Yes | Yes |
| `physicalName` | No | No |
| `physicalType` | No | **Yes** |
| `logicalType` | No | **Yes** (for properties) |
| `description` | No | **Yes** |
| `businessName` | No | No |
| `authoritativeDefinitions` | No | No |
| `quality` | No | No |
| `tags` | No | No |
| `customProperties` | No | No |

## Object-Specific Fields

| Field | Required by ODCS | Required by Localiza |
|-------|------------------|----------------------|
| `dataGranularityDescription` | No | **Yes** (one sentence — e.g., "one row per vehicle per day") |

## Property-Specific Fields

| Field | Description |
|-------|-------------|
| `primaryKey`, `primaryKeyPosition` | boolean + int (starts at 1) |
| `logicalType` | `string`, `date`, `timestamp`, `time`, `number`, `integer`, `object`, `array`, `boolean` |
| `logicalTypeOptions` | Extra metadata per logical type (see below) |
| `physicalType` | Native SQL type (`VARCHAR(2)`, `DOUBLE`, `TIMESTAMP`…) |
| `required` | boolean — nullability. Default `false` |
| `unique` | boolean. Default `false` |
| `partitioned`, `partitionKeyPosition` | boolean + int |
| `classification` | `confidential`, `restricted`, `public`, etc. |
| `encryptedName` | Name of sibling column holding the encrypted variant |
| `transformSourceObjects`, `transformLogic`, `transformDescription` | Lineage |
| `examples` | List of sample values |
| `criticalDataElement` | boolean |
| `items` | Item definition when `logicalType: array` |

## SQL → `logicalType` Mapping

| SQL (Iceberg / Hive) | `logicalType` |
|----------------------|---------------|
| `INT`, `INTEGER`, `BIGINT`, `SMALLINT`, `TINYINT` | `integer` |
| `FLOAT`, `DOUBLE`, `DECIMAL`, `NUMERIC`, `REAL` | `number` |
| `STRING`, `VARCHAR`, `CHAR`, `TEXT` | `string` |
| `BOOLEAN`, `BOOL` | `boolean` |
| `DATE` | `date` |
| `TIMESTAMP`, `TIMESTAMPTZ`, `DATETIME` | `timestamp` |
| `TIME` | `time` |
| `ARRAY<…>` | `array` |
| `STRUCT<…>`, `MAP<…>` | `object` |

## `logicalTypeOptions` Vocabulary

### `string`
- `format`: `email`, `uuid`, `uri`, `ipv4`, `ipv6`, `password`, `byte`, `binary`
- `pattern`: ECMA-262 regex
- `minLength`, `maxLength`: int

### `date` / `timestamp` / `time`
- `format`: JDK `DateTimeFormatter` pattern (e.g., `yyyy-MM-dd`)
- `timezone`: boolean (value includes TZ info)
- `defaultTimezone`: `UTC`, `America/Sao_Paulo`, …
- `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`: string

### `integer` / `number`
- `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`: number
- `multipleOf`: number
- `format`: Rust-style (`i32`, `u64`, …)

### `array`
- `minItems`, `maxItems`: int
- `uniqueItems`: boolean

### `object`
- `minProperties`, `maxProperties`: int
- `required`: list of required property names

## Implementation — canonical object with properties

```yaml
schema:
  - id: inventario_veiculos_obj
    name: inventario_veiculos
    logicalType: object
    physicalType: table
    physicalName: inventario_veiculos
    description: "Iceberg table with daily vehicle positions."
    dataGranularityDescription: "One record per vehicle per day."
    properties:
      - id: vehicle_id_prop
        name: vehicle_id
        logicalType: integer
        physicalType: int
        description: "Unique vehicle identifier."
        primaryKey: true
        primaryKeyPosition: 1
        required: true
      - id: position_date_prop
        name: position_date
        logicalType: date
        physicalType: date
        description: "Reference date of the observation."
        partitioned: true
        partitionKeyPosition: 1
        logicalTypeOptions:
          format: "yyyy-MM-dd"
```

## Example — nested arrays

```yaml
schema:
  - name: orders
    logicalType: object
    properties:
      - name: items
        logicalType: array
        items:
          logicalType: object
          properties:
            - name: sku
              logicalType: string
            - name: quantity
              logicalType: integer
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `required` | `false` | Must be set to `true` for PK columns |
| `unique` | `false` | Does not imply `primaryKey` |
| `partitioned` | `false` | Turn on only for columns in the physical partition spec |

## See Also

- [fundamentals.md](fundamentals.md) — top-level header that precedes `schema[]`
- [references-and-pricing.md](references-and-pricing.md) — `schema[].relationships` for FKs
- [custom-properties.md](custom-properties.md) — per-property `customProperties`
- [../concepts/quality-section.md](../concepts/quality-section.md) — property-level `quality[]`
