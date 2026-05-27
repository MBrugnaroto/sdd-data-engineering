# Localiza Domain Heuristics — novo domínio vs adicionar a existente

> Heurísticas específicas do contexto M7-DS (Localiza) para decidir, no Passo 2 do [`SKILL.md`](../SKILL.md), se uma intenção do usuário deve virar **novo KB domain**, **novo sub-domain**, ou **novo concept/pattern dentro de um domínio existente**.

O default do projeto é **adicionar a um domínio existente**. Criar um domínio novo é decisão com custo (routing, agente updates, MCP validation overhead) — só vale a pena quando o escopo for grande o bastante para comportar ≥1 concept + ≥1 pattern, sem stretch.

---

## 1. As 3 perguntas (rode nessa ordem, pare na primeira resposta firme)

### P1 — "Existe um dos 10 domínios atuais cuja descrição cobre esse tema?"

Leia a coluna `description` de cada domínio em [`.cursor/kb/_index.yaml`](../../../kb/_index.yaml):

| Domínio | Descrição | Tópicos absorvidos |
|---------|-----------|--------------------|
| `spark` | PySpark e Spark SQL | DataFrame API, tuning, Real-Time Mode, Iceberg I/O do lado Spark |
| `sql-patterns` | SQL cross-dialect | Window functions, CTEs, deduplication, Spark SQL/Athena SQL |
| `data-modeling` | Schema design | Dimensional, Data Vault, SCD, schema evolution |
| `data-quality` | DQ, contratos, observability | Soda, GE, ODCS, PySpark tests, observability |
| `medallion` | Bronze/Silver/Gold (conceitual) | Transições de camada, DQ gates, schema evolution por camada |
| `lakehouse` | Open table formats | Iceberg, DuckLake, Glue Catalog (sub-domains: `iceberg`, `catalog`) |
| `aws` | AWS DE | Lambda, S3, Glue, Athena, SAM (sub-domains: `lambda`, `glue`) |
| `python` | Python patterns | Dataclasses, type hints, clean arch, ETL exceptions |
| `testing` | Test patterns | pytest, fixtures, Spark/Iceberg/Glue testing |
| `platform-patterns` | Convenções organizacionais M7-DS/Localiza | Layer naming (raw/context/semantic ↔ Medallion), audit columns `dl_*`, squad + ownership, bucket/paths S3, env hml/prod, domain codes, logging/exceptions |

Se a resposta é "sim", **vá para P2**. Se é "não", vá para P3.

### P2 — "O tema cabe em ≤2 arquivos (1 concept + 1 pattern) dentro desse domínio?"

- **Sim** → **adicione ao domínio existente**. Não crie novo.
- **Não** (precisa de 3+ arquivos, múltiplos sub-temas) → avalie sub-domain.

**Exemplos:**

| Intenção | Decisão | Porquê |
|----------|---------|--------|
| "Padrões de retry em Lambda" | 1 pattern em `aws/lambda/patterns/retry.md` | Tema fechado, já tem `lambda` sub-domain |
| "Iceberg branching" | 1 concept + 1 pattern em `lakehouse/iceberg/` | Sub-domain já existe |
| "Tuning de AQE no Spark 4" | 1 concept em `spark/concepts/aqe.md` + possível update em `performance-tuning.md` | Cabe em `spark` |
| "Athena: custos, tuning, partitioning, workgroups" | 4+ arquivos — considerar sub-domain `aws/athena/` | Escopo grande demais para patterns avulsos em `aws/` |

### P3 — "O tema é arquitetural/organizacional e não técnico de um produto específico?"

Este é o ponto onde um **domínio novo** se justifica. Exemplos do contexto Localiza:

| Intenção | Justifica novo domínio? | Nome sugerido |
|----------|------------------------|---------------|
| Convenções de naming de buckets, layers, ambientes da Localiza | **Não — já existe** | Adicionar em [`platform-patterns/`](../../../kb/platform-patterns/) (criado exatamente por esse motivo; é a home canônica dessas convenções) |
| Padrões de orquestração (Airflow DAG factory interno, retries cross-system) | **Sim** (se ≥3 padrões) | `orchestration/` |
| Runbooks de incidente / on-call (DE) | **Não (KB errado)** — é documentação operacional, vai em Confluence/Runbook externo |
| Glossário de termos do negócio (fleet, frota, veículo, condutor) | **Talvez** — provavelmente vai em `data-modeling` se for sobre dimensões, ou em `platform-patterns` se for nomenclatura organizacional |
| Cost optimization patterns (Athena + Glue + S3 lifecycle) | **Sim se transversal**, senão split em `aws/*/patterns/cost-*.md` | `cost-optimization/` |

> **Lição aprendida (2026-04):** `platform-patterns/` foi criado porque 4+ skills estavam duplicando as convenções organizacionais (bucket pattern, audit columns `dl_*`, squad `ll/ds/sp/hal`, layer naming raw/context/semantic). Antes de criar qualquer domínio novo "sobre convenções Localiza", **verifique se o conteúdo não cabe como concept/pattern em `platform-patterns/`**.

---

## 2. Red flags — NÃO criar domínio novo

Pare imediatamente e recuse criar domínio novo se qualquer um destes for verdade:

| Red flag | Razão | Onde vai o conteúdo |
|----------|-------|---------------------|
| Conteúdo é **tutorial/howto executável** ("primeiro rode X, depois Y") | É skill, não KB | Roteie para `skill-creator` |
| Conteúdo é **1 página só** e não vai crescer | Overhead de domínio não se paga | Pattern avulso em domínio existente |
| Conteúdo é **runbook operacional** (on-call, incident response) | KB é conhecimento reutilizável, não procedimento pontual | Fora do repo (Confluence, Notion, runbook tool) |
| Conteúdo é **schema de uma tabela específica** | Não é conhecimento, é dado | Data contract (veja `data-contracts-builder` skill) |
| Conteúdo é **decision record** (ADR) de UMA decisão | ADR vive em outro lugar no repo | `.cursor/sdd/features/{feature}/` ou `docs/adr/` |
| Conteúdo duplica material de docs oficiais sem valor agregado local | KB deve dar **contexto Localiza** sobre o tema | Reconsiderar — talvez não valha criar |

---

## 3. Borderline cases conhecidos

Casos que apareceram em evals/discussões e a resolução canônica:

**"Quero um KB sobre Glue jobs testing"**

- **Resolução:** `testing/patterns/spark-testing.md` já existe. Avalie se o novo conteúdo é **Glue-específico** (vai em `aws/glue/patterns/testing-glue-jobs.md` — já existe) ou **Iceberg-específico** (em `lakehouse/iceberg/patterns/testing-iceberg.md` — já existe). **Não crie** domínio `testing-glue/`.

**"KB sobre Iceberg time-travel"**

- **Resolução:** `lakehouse/iceberg/patterns/time-travel.md` — já existe. Se o usuário quer aprofundar, sugira editar o arquivo existente ou adicionar `concepts/time-travel-internals.md` em `lakehouse/iceberg/concepts/`.

**"Padrões de deploy com CodeBuild"**

- **Resolução:** `aws/glue/patterns/codebuild-deploy.md` já existe para Glue. Para Lambda, há `lambda/patterns/` — adicionar `codebuild-deploy.md` lá. Se o usuário quer um KB genérico "CI/CD para Data Engineering na Localiza", justifica domínio `ci-cd/` ou vira parte de `platform-patterns/` (como pattern `ci-cd-conventions.md`, alinhado com `bucket-and-path-conventions.md`).

**"Convenções de dbt project"**

- **Resolução:** dbt não está nos 10 domínios atuais. Se a squad adotou, vale domínio novo `dbt/`. Se é exploratório ("estamos avaliando dbt"), **não** crie KB — escreva ADR.

**"PII handling / LGPD compliance"**

- **Resolução:** transversal. Pode ser `compliance/` novo (se ≥3 padrões distintos) ou seção em `data-quality` (se for mais sobre validação de classificação). Puxar para conversa de squad — não decidir sozinho.

---

## 4. Sub-domain vs domínio novo

Sub-domains (como `aws/lambda/`, `aws/glue/`, `lakehouse/iceberg/`, `lakehouse/catalog/`) existem para **subtemas coesos dentro de um domínio pai**.

**Use sub-domain quando:**

- O tema pertence claramente a um domínio pai existente (serviço AWS, table format).
- Vai ter ≥3 arquivos próprios (justifica diretório).
- Benefícia de namespace próprio (evita colisão de nomes — `aws/lambda/patterns/error-handling.md` vs `python/patterns/error-handling.md`).

**Use domínio novo quando:**

- Tema não pertence a nenhum dos 10 pais existentes.
- Tem sua própria categoria mental (P3).
- Vai ter `entry_points` próprios que agentes vão resolver independentemente.

**Exemplo de decisão:**

- "KB sobre Redshift" → se Redshift é adotado → sub-domain `aws/redshift/` (pai existente, namespace faz sentido).
- "KB sobre Airflow" → domínio novo `orchestration/` (não há pai natural nos 9 atuais).

---

## 5. Escrevendo o resultado do Passo 2

Apresente ao usuário a decisão em tabela antes de pedir confirmação:

```text
Intenção:           "criar KB sobre padrões de retry em Lambda"
P1 (domínio existe?): SIM — aws (sub-domain lambda)
P2 (cabe em ≤2 arq?): SIM — 1 pattern suficiente
P3 (arquitetural?):  N/A

Decisão:            adicionar PATTERN ao domínio existente
Arquivo alvo:       .cursor/kb/aws/lambda/patterns/retry.md
Atualização:        _index.yaml > domains.aws.sub_domains.lambda.patterns

Confirma? [sim / quero domínio novo mesmo assim / cancelar]
```

Se o usuário escolher "quero domínio novo mesmo assim", **registre a justificativa** (1 frase) no próprio `index.md` do domínio novo, seção "Rationale for being a separate domain". Isso evita perguntas de auditoria no futuro.

---

## 6. Checklist final do Passo 2

- [ ] Rodei P1, P2, P3 nessa ordem.
- [ ] Considerei sub-domain antes de domínio novo.
- [ ] Verifiquei que nenhum red flag da seção 2 se aplica.
- [ ] Apresentei tabela de decisão ao usuário.
- [ ] Obtive confirmação explícita antes de seguir para Passo 3.
- [ ] Se domínio novo foi a escolha, documentei rationale no `index.md`.

---

## Referências

- [`.cursor/kb/_index.yaml`](../../../kb/_index.yaml) — catálogo atual de domínios.
- [`.cursor/kb/README.md`](../../../kb/README.md) — categorias e estrutura.
- [`kb-schemas.md`](kb-schemas.md) — schema de entrada ao registrar.
- [`mcp-validation-guide.md`](mcp-validation-guide.md) — confidence scoring pós-decisão.
- [`.cursor/skills/README.md`](../../README.md) — heurística Skill vs KB (Passo 0, anterior a este).
