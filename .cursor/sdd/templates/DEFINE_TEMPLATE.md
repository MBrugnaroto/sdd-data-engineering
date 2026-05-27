# DEFINE: {Feature Name}

> One-sentence description of what we're building

## Metadata

| Attribute | Value |
|-----------|-------|
| **Feature** | {FEATURE_NAME} |
| **Date** | {YYYY-MM-DD} |
| **Author** | {author} |
| **Status** | {Draft / In Progress / Needs Clarification / Ready for Design} |
| **Clarity Score** | {X}/15 |

---

## Problem Statement

{1-2 sentences describing the pain point we're solving. Be specific about who has the problem and what the impact is.}

---

## Target Users

| User | Role | Pain Point |
|------|------|------------|
| {User 1} | {Their role} | {What frustrates them} |
| {User 2} | {Their role} | {What frustrates them} |

---

## Goals

What success looks like (prioritized):

| Priority | Goal |
|----------|------|
| **MUST** | {Primary goal - non-negotiable for MVP} |
| **MUST** | {Another critical goal} |
| **SHOULD** | {Important but can defer if timeline tight} |
| **COULD** | {Nice-to-have if time permits} |

**Priority Guide:**
- **MUST** = MVP fails without this
- **SHOULD** = Important, but workaround exists
- **COULD** = Nice-to-have, cut first if needed

---

## Success Criteria

Measurable outcomes (must include numbers):

- [ ] {Metric 1: e.g., "Handle 1000 requests per minute"}
- [ ] {Metric 2: e.g., "Achieve 99.9% uptime"}
- [ ] {Metric 3: e.g., "Response time under 200ms"}

---

## Acceptance Tests

| ID | Scenario | Given | When | Then |
|----|----------|-------|------|------|
| AT-001 | {Happy path} | {Initial state} | {Action} | {Expected result} |
| AT-002 | {Error case} | {Initial state} | {Action} | {Expected result} |
| AT-003 | {Edge case} | {Initial state} | {Action} | {Expected result} |

---

## Out of Scope

Explicitly NOT included in this feature:

- {Item 1: What we're NOT doing}
- {Item 2: What's deferred to future}
- {Item 3: What's explicitly excluded}

---

## Constraints

| Type | Constraint | Impact |
|------|------------|--------|
| Technical | {e.g., "Must use existing database schema"} | {How this affects design} |
| Timeline | {e.g., "Must ship by Q1"} | {How this affects scope} |
| Resource | {e.g., "No additional infrastructure budget"} | {How this affects approach} |

---

## Technical Context

> Essential context for Design phase - prevents misplaced files and missed infrastructure needs.

| Aspect | Value | Notes |
|--------|-------|-------|
| **Deployment Location** | {src/ \| functions/ \| gen/ \| deploy/ \| custom path} | {Why this location} |
| **KB Domains** | {List domains from .cursor/kb/ relevant to this feature} | {Which patterns to consult} |
| **IaC Impact** | {New resources \| Modify existing \| None \| TBD} | {Infrastructure changes needed} |

**Why This Matters:**

- **Location** → Design phase uses correct project structure, prevents misplaced files
- **KB Domains** → Design phase pulls correct patterns from `.cursor/kb/`
- **IaC Impact** → Triggers infrastructure planning, avoids "works locally" failures

---

## Data Contract Requirements (if applicable)

> Preencha quando a feature **produz ou consome um dataset** (ETL, pipeline, tabela analítica).
> Esta seção é a **matéria-prima** que a fase `/design` usará para invocar a skill
> `data-contracts-builder` e gerar o contrato ODCS em `data-contracts/{db}.{table}.odcs.yaml`.
> Use linguagem de negócio — o contrato ODCS formaliza os detalhes técnicos.

### Dataset Identity

| Campo | Valor |
|-------|-------|
| **Database** | `m7_dl_{raw \| context \| semantic}_{domain}` |
| **Table** | `{table_name}` |
| **Layer** | Raw / Context / Semantic |
| **Domain** | {ex: fleet, finance, customer} |
| **Grain** | Uma linha representa... (ex: "um evento de telemetria por veículo por segundo") |
| **Tenant** (se multi-tenant) | {tenant_id} |

### Source Inventory

| Source | Type | Volume | Freshness esperada | Owner |
|--------|------|--------|--------------------|-------|
| {source_1} | S3 / Glue / Athena / API / Kafka | {~rows/day} | {ex: 5 min após o evento} | {Squad} |

### Schema Draft (columns de negócio)

> Lista preliminar. A skill derivará tipos técnicos a partir do DDL ou de samples na fase `/design`.

| Column | Type (negócio) | Constraints | PII? | Descrição |
|--------|----------------|-------------|------|-----------|
| {pk_col} | string / int / decimal | NOT NULL, UNIQUE | No | Chave primária... |
| {col_2} | timestamp | NOT NULL | No | ... |
| {col_3} | string | nullable | **Yes** | CPF mascarado em não-prod |

**Auditoria obrigatória (injetadas pela skill):** `contractCreatedTs`, `contractUpdatedTs`, `targetLayer`.

### SLA Expectation

| Aspecto | Valor | Unidade |
|---------|-------|---------|
| **Frequency** | {ex: hourly} | ISO 8601 (PT1H, P1D) |
| **Latency** | {ex: 15min após chegada do evento} | ISO 8601 (PT15M) |
| **Max staleness tolerável** | {ex: 2h} | ISO 8601 (PT2H) |
| **Janela de reprocessamento** | {ex: últimas 24h} | ISO 8601 (P1D) |

### Ownership

| Papel | Pessoa / Squad |
|-------|----------------|
| **Business Owner** | {ex: Squad Fleet — João Silva} |
| **Technical Owner** | {ex: Squad Data — Maria Souza} |
| **Support channel** | {Slack #squad-xxx / email / pager} |

### Business Quality Rules (regras do negócio)

> Regras expressas em linguagem de negócio. O contrato ODCS as formaliza;
> o agente `data-quality-analyst` deriva GE/Soda a partir delas no `/build`.

- {ex: receita total ≥ 0 por linha}
- {ex: CPF é único dentro do tenant}
- {ex: status_evento ∈ {'OK', 'ERRO', 'PENDENTE'}}
- {ex: timestamp_evento não pode estar no futuro}

### PII & Compliance

- [ ] Contém PII? {Sim/Não} — Se sim, listar colunas na tabela de Schema acima
- [ ] Requer mascaramento em não-prod? {Sim/Não}
- [ ] Retenção regulatória (LGPD/GDPR)? {N anos / sem retenção / TBD}

### Consumer Expectations (quem consome)

| Consumidor | Uso | SLA crítico? |
|------------|-----|--------------|
| {ex: Dashboard Fleet} | Visualização horária | Sim — latência < 1h |
| {ex: ML Feature Store} | Treinamento diário | Não — daily batch OK |

---

## Assumptions

Assumptions that if wrong could invalidate the design:

| ID | Assumption | If Wrong, Impact | Validated? |
|----|------------|------------------|------------|
| A-001 | {e.g., "Database can handle expected load"} | {Would need caching layer} | [ ] |
| A-002 | {e.g., "Request volume stays under 1000/hour"} | {Would need rate limiting} | [ ] |
| A-003 | {e.g., "Users have modern browsers"} | {Would need polyfills for legacy support} | [ ] |

**Note:** Validate critical assumptions before DESIGN phase. Unvalidated assumptions become risks.

---

## Clarity Score Breakdown

| Element | Score (0-3) | Notes |
|---------|-------------|-------|
| Problem | {0-3} | {Why this score} |
| Users | {0-3} | {Why this score} |
| Goals | {0-3} | {Why this score} |
| Success | {0-3} | {Why this score} |
| Scope | {0-3} | {Why this score} |
| **Total** | **{X}/15** | |

**Scoring Guide:**
- 0 = Missing entirely
- 1 = Vague or incomplete
- 2 = Clear but missing details
- 3 = Crystal clear, actionable

**Minimum to proceed: 12/15**

---

## Open Questions

{List any remaining questions that need answers before Design phase. If none, state "None - ready for Design."}

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | {YYYY-MM-DD} | define-agent | Initial version |

---

## Next Step

**Ready for:** `/design .cursor/sdd/features/DEFINE_{FEATURE_NAME}.md`
