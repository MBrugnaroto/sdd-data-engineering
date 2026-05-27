# Skill ou KB? — Guia de decisão

> Documento de apoio para decidir **onde** colocar um conteúdo novo: `.cursor/skills/` ou `.cursor/kb/`.
> Leia antes de criar qualquer coisa nova nessas pastas.

---

## TL;DR

| Se você vai... | Vá para... |
|---|---|
| **Gerar** um artefato (código, YAML, diagrama, scaffolding) | `skills/` |
| **Documentar** um conceito, padrão ou trade-off | `kb/` |
| **Validar** input/output contra um schema ou regra | `skills/` (com `scripts/validate.py`) |
| **Explicar** uma convenção organizacional reutilizável | `kb/` (de preferência `kb/platform/`) |
| **Automatizar** um fluxo repetível com perguntas adaptativas | `skills/` |
| **Fornecer** referência que ≥2 agentes/skills vão consumir | `kb/` |

Se a resposta ficou "os dois" → o padrão correto é **uma Skill que referencia um KB**, nunca duplicar.

---

## A distinção de uma linha

- **KB = conhecimento declarativo** que agents **leem para raciocinar**.
- **Skill = capacidade procedural** que o agente **executa para produzir um artefato**.

Se você escrever muito "primeiro faça X, depois Y, depois Z" → é Skill.
Se você escrever muito "X é Y porque Z, e tem trade-off W" → é KB.

---

## Árvore de decisão

```text
                         ┌─────────────────────────────────┐
                         │ Vou criar conteúdo novo.        │
                         │ Skill ou KB?                    │
                         └──────────────┬──────────────────┘
                                        │
                  ┌─────────────────────┴─────────────────────┐
                  ▼                                           ▼
        ┌───────────────────┐                       ┌────────────────────┐
        │ Produz um         │                       │ É conhecimento     │
        │ ARTEFATO concreto │ ─── NÃO ───────────── │ (fatos, padrões,   │
        │ (arquivo gerado)? │                       │ trade-offs)?       │
        └──────────┬────────┘                       └─────────┬──────────┘
                   │ SIM                                      │ SIM
                   ▼                                          ▼
        ┌───────────────────┐                       ┌────────────────────┐
        │ Tem fluxo         │                       │ Será consumido por │
        │ repetível +       │                       │ 2+ consumidores    │
        │ validação +       │                       │ (agents, skills,   │
        │ templates?        │                       │ commands)?         │
        └──────────┬────────┘                       └─────────┬──────────┘
                   │ SIM                                      │
                   ▼                                     ┌────┴────┐
        ┌───────────────────┐                            │         │
        │   → SKILL         │                          SIM        NÃO
        │   em skills/{nome}│                            │         │
        └───────────────────┘                            ▼         ▼
                                                   ┌─────────┐ ┌──────────────┐
                                                   │ → KB    │ │ Pode ficar   │
                                                   │ em kb/  │ │ interno à    │
                                                   │ {domain}│ │ skill (mas   │
                                                   └─────────┘ │ documente a  │
                                                               │ decisão)     │
                                                               └──────────────┘
```

---

## Heurística em 3 perguntas (decisão rápida)

Responda as 3. Se o resultado for contraditório, prevalece a regra 3.

**1. "Alguém precisa *ler* isso para decidir, ou precisa *rodar* isso para produzir?"**

- Ler → **KB**
- Rodar → **Skill**

**2. "Quantos consumidores distintos (agents, skills, commands) vão usar esse conteúdo?"**

- 1 → pode ser interno à skill (seção dentro do `SKILL.md`)
- 2+ → **KB** (promova para domínio compartilhado)

**3. "Se eu mudar esse conteúdo, quantos lugares eu tenho que atualizar?"**

- 1 → onde já está tudo bem
- 2+ → **KB**, sem exceção. Duplicação é o antipadrão #1 deste projeto.

---

## Critérios detalhados

### Crie uma **Skill** quando pelo menos 2 destes forem verdade:

- [ ] O output é um **artefato gerado** (arquivos, código, YAML, JSON, HTML, diagrama).
- [ ] Existe **procedimento repetível com validação** (schema, regex, tipos permitidos).
- [ ] O usuário vai disparar por **intenção** ("criar", "gerar", "validar", "scaffold"), e você precisa de priority de atenção via `description`.
- [ ] Faz sentido ter **evals** (input → output esperado).
- [ ] Há **tooling executável** (render, introspect, id_generator, version_bumper).
- [ ] O conteúdo tem **perguntas adaptativas** (o fluxo muda conforme respostas do usuário).

### Crie um **KB** quando pelo menos 2 destes forem verdade:

- [ ] É **conhecimento declarativo** consumido para *raciocinar*, não para produzir artefato.
- [ ] **Múltiplos agentes/skills** precisam da mesma informação (cross-cutting).
- [ ] O conteúdo **muda pouco** e precisa estar grounded (MCP-validated, fonte oficial citada).
- [ ] É **pattern / concept / trade-off** de tecnologia ou convenção organizacional.
- [ ] Encaixa em um dos 10 domínios existentes no `_index.yaml` (ou justifica um novo).
- [ ] Faz sentido ter **`index.md` + `quick-reference.md` + `concepts/` + `patterns/`**.

---

## Zonas cinzentas (onde a decisão erra mais)

### 1. Convenções organizacionais (naming, layers, auditoria)

**Exemplo:** `raw / context / semantic` vs `bronze / silver / gold`, colunas `dl_applied_by`, squad format `ll/ds/sp/hal`.

- **Errado:** duplicar em cada skill que precisa (etl-scaffolding, data-contracts-builder, fixtures…).
- **Certo:** **KB** em `kb/platform/` (ou domínio equivalente). Skills referenciam.

### 2. Documentação de runtime (Glue, Lambda, EMR)

**Exemplo:** "o que tem e o que não tem no Glue ETL 5.0".

- **Errado:** `skills/etl-scaffolding/references/glue-etl.md` isolado.
- **Certo:** **KB** em `kb/aws/glue/` (já existe!). A skill consome.

### 3. Referências de spec (ODCS, Iceberg format)

**Exemplo:** schema ODCS v3.1.0, campos válidos, significado de cada seção.

- **Errado:** `skills/data-contracts-builder/references/odcs-overview.md` + `schema.md` + `fundamentals.md`.
- **Certo:** **KB** em `kb/data-quality/` ou novo domínio `kb/data-contracts/`. A skill consome.

### 4. Templates (Jinja2, HTML, JSON)

**Exemplo:** `__JOB__.py.j2`, `conftest.py.j2`.

- **Sempre Skill.** Templates não são conhecimento, são scaffolding.

### 5. Scripts executáveis (validators, generators)

- **Sempre Skill.** Ponto.

### 6. Regras procedurais curtas dentro de uma skill

**Exemplo:** "nunca inclua `getResolvedOptions`", "entry point Lambda é `lambda_handler`".

- **OK manter no `SKILL.md`** se é específico daquela skill e curto.
- **Promova para KB** se a regra aparece em outra skill ou agent.

---

## Teste de promoção para KB

Se você se pegar escrevendo qualquer um destes dentro de uma skill, **pare e considere promover**:

1. `skills/{nome}/references/{algo-que-não-é-específico-desta-skill}.md`
2. Uma seção do `SKILL.md` que explica "como funciona X" (em vez de "como fazer X").
3. Uma regra que você suspeita que outra skill vai precisar nos próximos 3 meses.
4. Um conteúdo que duplica (mesmo que parcialmente) algo já escrito em outro lugar.
5. Uma tabela de trade-offs entre tecnologias.

---

## Padrão recomendado: Skill consome KB

Skills devem ser **magras** e delegar conhecimento ao KB.

### Estrutura ideal

```text
skills/{skill-name}/
├── SKILL.md              # procedimento + regras específicas da skill
├── scripts/              # executáveis (generate.py, validate.py, render.py)
├── assets/               # templates, schemas, exemplos
├── evals/                # casos de teste
└── references/           # OPCIONAL — apenas dicas procedurais específicas desta skill
```

```text
kb/{domain}/
├── index.md              # navegação
├── quick-reference.md    # cheat sheet
├── concepts/             # "o que é X"
└── patterns/             # "como se faz X na prática"
```

### Declare dependências (recomendado)

Adicione no frontmatter do `SKILL.md` quais domínios KB a skill consome:

```yaml
---
name: etl-scaffolding
description: ...
kb_domains:
  - aws
  - medallion
  - platform
---
```

Isso torna explícito o grafo Skill → KB e facilita:
- Saber o que atualizar quando o KB muda.
- Onboarding de novos contribuidores.
- Descobrir dependências transitivas.

---

## Exemplos dos casos atuais do projeto

> **Nota:** os itens marcados **✅ Resolvido** foram migrados durante os refactors de Data Contracts (0.3.0) e ETL Scaffolding (0.4.0). Mantidos aqui como referência histórica do padrão de decisão.

| Conteúdo | Onde está hoje | Onde deveria estar | Motivo | Status |
|---|---|---|---|---|
| `localiza-conventions.md` | `skills/data-contracts-builder/references/` (reduzido) + `kb/platform-patterns/` | `kb/platform-patterns/` + skill-specific residue | Cross-cutting (≥3 consumidores) | ✅ **Resolvido em 0.3.0** |
| `common-conventions.md` (layers, buckets) | `kb/platform-patterns/` + `kb/medallion/` + residue em `skills/etl-scaffolding/references/` | `kb/platform-patterns/` + `kb/medallion/` | Já duplicava `kb/medallion/` | ✅ **Resolvido em 0.4.0** |
| `glue-etl.md`, `emr-spark.md` | `kb/aws/glue/` + `kb/aws/emr/` + thin-bridge em `skills/etl-scaffolding/references/` | `kb/aws/glue/` + `kb/aws/emr/` | `kb/aws/glue/` já existia; `kb/aws/emr/` criado | ✅ **Resolvido em 0.4.0** |
| `odcs-overview.md`, `schema.md`, `fundamentals.md` | `kb/data-contracts/` | `kb/data-contracts/` | Spec universal, múltiplos consumidores | ✅ **Resolvido em 0.3.0** |
| Templates Jinja2 (`.j2`) | `skills/*/assets/` | **Ficar onde está** | Template não é conhecimento | — |
| `conftest.py` inline na skill | `skills/spark-iceberg-fixtures/SKILL.md` | **Ficar onde está** | Artefato gerado, escopo cirúrgico | — |
| Regra "nunca `getResolvedOptions`" | `skills/etl-scaffolding/SKILL.md` + `kb/aws/glue/concepts/python-shell.md` | **Ambos**: skill (regra crítica) + KB (anti-pattern callout) | Promovido para KB com reforço na skill | ✅ **Resolvido em 0.4.0** |

---

## Checklist antes de criar algo novo

Antes de `mkdir skills/{nome}` ou `mkdir kb/{domain}`:

- [ ] Li este documento inteiro.
- [ ] Rodei a [Heurística em 3 perguntas](#heurística-em-3-perguntas-decisão-rápida).
- [ ] Verifiquei se o conteúdo **já existe** em outro lugar (`rg` em `.cursor/kb/` e `.cursor/skills/`).
- [ ] Se é KB, checei se encaixa em um dos 10 domínios existentes (`kb/_index.yaml`).
- [ ] Se é Skill, verifiquei se não estou só replicando conhecimento que deveria virar KB.
- [ ] Se é zona cinzenta, escolhi deliberadamente e documentei a decisão.

---

## Quando em dúvida

**Default = KB.** É mais fácil promover uma seção de KB para Skill (quando você descobrir que precisa gerar artefato) do que extrair conhecimento de dentro de uma Skill inchada.

Se a dúvida persistir, leia `.cursor/kb/README.md` e os `SKILL.md` de referência:
- `.cursor/skills/spark-iceberg-fixtures/SKILL.md` — exemplo de **skill magra** (artefato único, zero `references/`).
- `.cursor/skills/etl-scaffolding/SKILL.md` — exemplo de **skill complexa** (com `references/` que hoje tem débito arquitetural).

---

## Criação automatizada

Depois de decidir **Skill** ou **KB** acima, use a skill criadora correspondente — não scaffoldeie manualmente. As duas são *full-symmetric* e se conhecem mutuamente: se você entrar na errada, ela mesma redireciona no passo 0.

| Decisão | Skill criadora | Slash command |
|---|---|---|
| **Skill** (gerar artefato) | [`.cursor/skills/skill-creator/SKILL.md`](skill-creator/SKILL.md) | — |
| **KB** (documentar conhecimento) | [`.cursor/skills/kb-creator/SKILL.md`](kb-creator/SKILL.md) | `/create-kb <domain>` |

Ambas reusam a mesma infra de evals (`skill-creator/scripts/run_loop.py`, `aggregate_benchmark.py`, `generate_review.py`, `improve_description.py`), então qualidade e otimização de `description` são comparáveis.

> **Regra de ouro:** se você se pegou escrevendo `mkdir skills/...` ou `mkdir kb/...` na mão, pare e dispare a skill criadora. Ela roda a heurística de 3 perguntas antes de qualquer scaffold, aplica templates corretos e registra o artefato onde precisa.

---

## Links relacionados

- [`.cursor/kb/README.md`](../kb/README.md) — arquitetura KB-First e domínios.
- [`.cursor/kb/_index.yaml`](../kb/_index.yaml) — registry machine-readable dos domínios.
- [`.cursor/skills/skill-creator/SKILL.md`](skill-creator/SKILL.md) — skill que cria (e otimiza) outras skills. Rode quando a decisão acima for **Skill**.
- [`.cursor/skills/kb-creator/SKILL.md`](kb-creator/SKILL.md) — skill que cria e registra novos domínios KB. Rode quando a decisão acima for **KB** (ou use `/create-kb`).
- [`.cursor/commands/knowledge/create-kb.md`](../commands/knowledge/create-kb.md) — wrapper fino do slash `/create-kb` sobre `kb-creator`.
- [`.cursor/agents/README.md`](../agents/README.md) — como agents consomem KB via `kb_domains`.
