# DESIGN: {Feature Name}

> Technical design for implementing {Feature Name}

## Metadata

| Attribute | Value |
|-----------|-------|
| **Feature** | {FEATURE_NAME} |
| **Date** | {YYYY-MM-DD} |
| **Author** | design-agent |
| **DEFINE** | [DEFINE_{FEATURE}.md](./DEFINE_{FEATURE}.md) |
| **Status** | Draft / Ready for Build |

---

## Architecture Overview

```text
┌─────────────────────────────────────────────────────┐
│                   SYSTEM DIAGRAM                     │
├─────────────────────────────────────────────────────┤
│                                                      │
│  {ASCII diagram showing components and data flow}   │
│                                                      │
│  [Input] → [Component A] → [Component B] → [Output] │
│                ↓                 ↓                   │
│           [Storage]         [External API]          │
│                                                      │
└─────────────────────────────────────────────────────┘
```

---

## Components

| Component | Purpose | Technology |
|-----------|---------|------------|
| {Component A} | {What it does} | {Tech stack} |
| {Component B} | {What it does} | {Tech stack} |
| {Component C} | {What it does} | {Tech stack} |

---

## Key Decisions

### Decision 1: {Decision Name}

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | {YYYY-MM-DD} |

**Context:** {Why this decision was needed}

**Choice:** {What we decided to do}

**Rationale:** {Why this is the right choice}

**Alternatives Rejected:**
1. {Option A} - Rejected because {reason}
2. {Option B} - Rejected because {reason}

**Consequences:**
- {Trade-off we accept}
- {Benefit we gain}

---

### Decision 2: {Decision Name}

{Repeat structure above}

---

## File Manifest

| # | File | Action | Purpose | Agent | Dependencies |
|---|------|--------|---------|-------|--------------|
| 1 | `{path/to/file.py}` | Create | {Purpose} | @{agent-name} | None |
| 2 | `{path/to/config.yaml}` | Create | {Purpose} | @{agent-name} | None |
| 3 | `{path/to/handler.py}` | Create | {Purpose} | @{agent-name} | 1, 2 |
| 4 | `{path/to/test.py}` | Create | {Purpose} | @{agent-name} | 3 |

**Total Files:** {N}

---

## Agent Assignment Rationale

> Agents discovered from `.cursor/agents/` - Build phase invokes matched specialists.

| Agent | Files Assigned | Why This Agent |
|-------|----------------|----------------|
| @{agent-1} | 1, 3 | {Specialization match: e.g., "API routing patterns"} |
| @{agent-2} | 2 | {Specialization match: e.g., "data validation models"} |
| @{agent-3} | 4 | {Specialization match: e.g., "test fixtures"} |
| (general) | {if any} | {No specialist found - Build handles directly} |

**Agent Discovery:**
- Scanned: `.cursor/agents/**/*.md`
- Matched by: File type, purpose keywords, path patterns, KB domains

---

## Code Patterns

### Pattern 1: {Pattern Name}

```python
# {Brief description of when to use this pattern}

{Copy-paste ready code snippet}
```

### Pattern 2: {Pattern Name}

```python
{Copy-paste ready code snippet}
```

### Pattern 3: Configuration Structure

```yaml
# config.yaml structure
{YAML configuration template}
```

---

## Data Flow

```text
1. {Step 1: e.g., "User submits request via API"}
   │
   ▼
2. {Step 2: e.g., "Request validated and queued"}
   │
   ▼
3. {Step 3: e.g., "Background worker processes request"}
   │
   ▼
4. {Step 4: e.g., "Results stored in database"}
```

---

## Integration Points

| External System | Integration Type | Authentication |
|-----------------|-----------------|----------------|
| {System A} | {REST API / SDK / Queue} | {Method} |
| {System B} | {REST API / SDK / Queue} | {Method} |

---

## Testing Strategy

| Test Type | Scope | Files | Tools | Coverage Goal |
|-----------|-------|-------|-------|---------------|
| Unit | Functions | `{test files}` | {test framework} | 80% |
| Integration | API calls | `{integration test files}` | {test framework + mocks} | Key paths |
| E2E | Full flow | Manual | - | Happy path |

---

## Error Handling

| Error Type | Handling Strategy | Retry? |
|------------|-------------------|--------|
| {Error A} | {How to handle} | Yes/No |
| {Error B} | {How to handle} | Yes/No |
| {Error C} | {How to handle} | Yes/No |

---

## Configuration

| Config Key | Type | Default | Description |
|------------|------|---------|-------------|
| `{key_1}` | string | `{default}` | {What it controls} |
| `{key_2}` | int | `{default}` | {What it controls} |
| `{key_3}` | bool | `{default}` | {What it controls} |

---

## Security Considerations

- {Security consideration 1}
- {Security consideration 2}
- {Security consideration 3}

---

## Observability

| Aspect | Implementation |
|--------|----------------|
| Logging | {Approach: e.g., "Structured JSON logging"} |
| Metrics | {Approach: e.g., "Custom metrics via monitoring service"} |
| Tracing | {Approach: e.g., "OpenTelemetry spans"} |

---

## Data Contract (if applicable)

> Preencha quando a feature é um **dataset** (ETL, pipeline, tabela analítica).
> O contrato ODCS foi gerado pela skill `data-contracts-builder` a partir da seção
> `Data Contract Requirements` do DEFINE e vive em `data-contracts/{database}.{table}.odcs.yaml`.
> Esta seção do DESIGN **referencia** o contrato e documenta as decisões-chave —
> ela não duplica o YAML.

### Contract Artifact

| Atributo | Valor |
|----------|-------|
| **File** | [`data-contracts/{database}.{table}.odcs.yaml`](../../data-contracts/{database}.{table}.odcs.yaml) |
| **Spec** | ODCS v3.1.0 |
| **Contract ID** | `{uuid-deterministic}` (derivado de `{database}.{table}`) |
| **Version** | `1.0.0` (semver) |
| **Status** | `draft` (vira `active` após `/build`) |
| **Generation mode** | `interactive` / `batch` / `fast-forward` (validate-only) |

### Key Excerpts

**`dataProduct` block:**

```yaml
dataProduct:
  id: {uuid}
  name: {database}.{table}
  domain: {domain}
  tenant: {tenant or "shared"}
  layer: {raw|context|semantic}
```

**`slaProperties` (SLA formalizado):**

```yaml
slaProperties:
  - property: frequency
    value: PT1H
  - property: latency
    value: PT15M
  - property: generalAvailability
    value: "YYYY-MM-DD"
```

**`team` (ownership):**

```yaml
team:
  name: {squad}
  businessOwner: {email}
  technicalOwner: {email}
```

**Schema summary:** {N} colunas (ver YAML para detalhes); PII colunas: {listar ou "nenhuma"}.

**Quality rules:** {N} regras ODCS (`quality[]`) — a serem materializadas em GE/Soda pelo agente `data-quality-analyst` no `/build`.

### Key Decisions (contract-specific)

| Decisão | Escolha | Rationale |
|---------|---------|-----------|
| Grain | {ex: evento por segundo} | {...} |
| Partition Key | {ex: dt (date)} | {query patterns + volume} |
| Primary Key | {coluna(s)} | {...} |
| Evolution policy | additive-only / full-rewrite | {...} |

### Contract Validation

- [ ] `python .cursor/skills/data-contracts-builder/scripts/validate.py --localiza data-contracts/{db}.{table}.odcs.yaml` → OK
- [ ] Review manual: owners confirmaram; SLA realista; PII marcada corretamente
- [ ] Referenciado no File Manifest como input do `/build` (passar ao `etl-scaffolding` e `data-quality-analyst`)

---

## Runtime Selection (if dataset feature)

> Preencha quando a feature é um dataset que será gerado pela skill `etl-scaffolding` no `/build`.
> O `build-agent` consome estes campos para montar o `answers.json` (ver WORKFLOW_CONTRACTS.yaml → build.input.conditional_files.consumed_by.skill:etl-scaffolding).

| Campo | Obrigatório | Valores aceitos | Origem |
|-------|-------------|-----------------|--------|
| `runtime` | sim | `glue-etl` / `emr-spark` / `glue-python-shell` / `lambda` | DESIGN |
| `engine` | só p/ python-shell/lambda | `polars` / `athena` | DESIGN |
| `destination` | só p/ lambda | `s3-parquet` / `iceberg` | DESIGN |
| `project_name` | sim | kebab-case (ex: `m7-ds-fleet-positions`) | DESIGN |
| `project_description` | sim | frase curta | DESIGN |
| `include_schema_evolution` | não | bool, default `true` | DESIGN |
| `include_table_maintenance` | não | bool, default `true` (só runtimes Spark) | DESIGN |
| `env_default` | não | `dev` / `hml` / `prod` (default `dev`) | DESIGN |

Campos **prefill automático via ODCS** (não precisa declarar): `database_name`, `table_name`, `layer`, `squad`.

---

## Pipeline Architecture (if applicable)

> Include this section when the feature involves data pipelines, ETL, or analytics.

### DAG Diagram

```text
[Source A] ──extract──→ [Raw Layer] ──transform──→ [Staging] ──model──→ [Marts]
[Source B] ──extract──↗       ↓                       ↓              ↓
                          [Archive]            [Quality Gate]   [Dashboard]
```

### Partition Strategy

| Table | Partition Key | Granularity | Rationale |
|-------|-------------|-------------|-----------|
| {table_1} | {column} | {daily / monthly} | {Query patterns, volume} |

### Incremental Strategy

| Model | Strategy | Key Column | Lookback |
|-------|----------|------------|----------|
| {model_1} | {incremental_by_time / unique_key / full_refresh} | {column} | {N days} |

### Schema Evolution Plan

| Change Type | Handling | Rollback |
|-------------|----------|----------|
| New column | {Add with DEFAULT, backfill async} | {Drop column} |
| Type change | {Dual-write period, then migrate} | {Revert type} |
| Column removal | {Deprecate in contract, remove after N days} | {Re-add column} |

### Data Quality Gates

| Gate | Tool | Threshold | Action on Failure |
|------|------|-----------|-------------------|
| {Null check on PKs} | {pytest / GE} | {0 nulls} | {Block pipeline} |
| {Row count delta} | {pytest / GE} | {<10% variance} | {Alert + continue} |
| {Freshness check} | {custom / GE} | {< N hours} | {Alert} |

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | {YYYY-MM-DD} | design-agent | Initial version |

---

## Next Step

**Ready for:** `/build .cursor/sdd/features/DESIGN_{FEATURE_NAME}.md`
