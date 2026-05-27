---
name: kb-creator
description: Cria domínios de conhecimento estruturados em `.cursor/kb/{domain}/` para agentes consultarem (concepts, patterns, quick-reference). Use quando precisar DOCUMENTAR conhecimento reutilizável — padrões, trade-offs, convenções, conceitos técnicos — que múltiplos agentes vão LER para tomar decisões. Triggers "documentar padrão X", "consolidar conhecimento sobre Y", "criar referência para Z", "KB sobre W". NÃO use para GERAR artefatos (código, YAML, scaffolds, diagramas) — esses casos vão para skill-creator ou skills específicas como etl-scaffolding, data-contracts-builder.
kb_domains: []
---

# kb-creator — Gerador de domínios de Knowledge Base

Esta skill cria um novo domínio de KB sob `.cursor/kb/{domain}/` seguindo o layout padrão do projeto (`index.md`, `quick-reference.md`, `concepts/`, `patterns/`) e o registra em `.cursor/kb/_index.yaml`. É a contraparte simétrica de `skill-creator`: onde `skill-creator` produz uma capacidade procedural (skill), esta skill produz conhecimento declarativo (KB) consumido por múltiplos agentes.

## Filosofia

> **KB = conhecimento declarativo** que agentes **leem para raciocinar** (fatos, conceitos, trade-offs, padrões, convenções).
> **Skill = capacidade procedural** que o agente **executa para produzir um artefato**.

Se você estiver escrevendo muito "primeiro faça X, depois Y, depois Z" — é Skill, não KB. Pare e roteie para `skill-creator`.
Se você estiver escrevendo muito "X é Y **porque** Z, e tem trade-off W" — é KB. Continue.

O default quando em dúvida é **KB**: é mais fácil promover uma seção de KB para Skill (quando se descobre que há geração de artefato) do que extrair conhecimento de dentro de uma Skill inchada.

## Escopo

**Faz:**
- Roda a **heurística de decisão** de [`.cursor/skills/README.md`](../README.md) antes de qualquer coisa, e **redireciona** para `skill-creator` se o pedido for gerar artefato.
- Faz **scope check** contra os 10 domínios já existentes em `_index.yaml` e sugere adicionar `concept`/`pattern` ao domínio existente quando houver overlap alto (em vez de criar domínio novo).
- Faz **scaffold** da estrutura padrão copiando templates de `.cursor/kb/_templates/`.
- Conduz um **interview loop** adaptativo para preencher `index.md`, `quick-reference.md`, ≥1 `concept` e ≥1 `pattern`.
- **Valida** que cada arquivo respeita os limites (`quick_reference ≤ 100`, `concept ≤ 150`, `pattern ≤ 200`) e tem frontmatter/estrutura esperados.
- **MCP-valida** o conteúdo gerado e anota confidence scores (HIGH/MEDIUM/LOW conforme Agreement Matrix do [`.cursor/kb/README.md`](../../kb/README.md)).
- **Registra** o domínio em `_index.yaml` com confidence scores e entry points.
- (Opcional, full-symmetry com `skill-creator`) gera test prompts de agentes que consumiriam o KB, roda evals e roda `improve_description.py` contra o frontmatter do `index.md`.

**Não faz:**
- Não gera código executável (scripts, templates Jinja2, scaffolding). Isso é trabalho de `skill-creator` + skill específica.
- Não duplica templates de `.cursor/kb/_templates/`. Sempre aponta e reutiliza.
- Não cria domínio novo quando um existente já cobre o tema. O comportamento default é **adicionar concept/pattern** ao domínio existente.
- Não registra o domínio em catálogos externos. Apenas atualiza `_index.yaml`.

## Fluxo de execução

Quando a skill é acionada, siga **exatamente** esta sequência de 10 passos (0–9). Os Passos 0–7 são obrigatórios. Os Passos 8–9 são opcionais (full-symmetry com `skill-creator`) e devem ser executados **apenas quando o usuário pedir** ou quando o critério de aceite exigir.

| Passo | Nome | Obrigatório? |
|-------|------|--------------|
| 0 | Heurística de decisão (fast-path + 3 perguntas + auto-redirect) | **Sim (não pulável, gate bloqueante)** |
| 1 | Capture intent | Sim |
| 2 | Scope check | Sim |
| 3 | Scaffold | Sim |
| 4 | Populate (interview + validação de limites) | Sim |
| 5 | MCP-validate | Sim |
| 6 | Register no `_index.yaml` | Sim |
| 7 | Quality gate | Sim |
| 8 | Eval loop | Opcional |
| 9 | Description optimization | Opcional |

### Passo 0 — Heurística de decisão (obrigatório, não pulável)

> **Gate:** este passo é **bloqueante**. Não prossiga para o Passo 1 sem concluir o Passo 0 com resultado = **KB**.
> Se você se pegar coletando nome de domínio, perguntando sobre templates ou escrevendo `index.md` sem ter passado por aqui, **pare** — você pulou o gate.

#### 0.A — Fast-path: detecção por sinal léxico (antes das 3 perguntas)

Varra a mensagem original do usuário por verbos/substantivos que indicam **geração de artefato**. Se qualquer um aparecer como intenção principal, vá direto para a ação de redirecionamento em **0.C** — **sem** rodar as 3 perguntas:

| Sinal no pedido do usuário                                                                                                                                     | Roteie para                                            |
|----------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------|
| "gerar código", "gerar scaffolding", "scaffold", "criar projeto", "criar job", "boilerplate", "template Jinja", "conftest", "script Python"                    | `skill-creator` ou `etl-scaffolding` (se Glue/Lambda)  |
| "gerar YAML", "gerar contrato", "criar contrato de dados", "ODCS", "data contract", "documentar tabela antes do job"                                           | `data-contracts-builder`                               |
| "fazer diagrama", "desenhar arquitetura", "Excalidraw", "fluxograma"                                                                                           | `excalidraw-diagram` ou `visual-explainer`             |
| "criar fixtures", "conftest pra Spark", "fixtures de Iceberg"                                                                                                  | `spark-iceberg-fixtures`                               |
| "criar uma skill nova", "escrever uma skill", "skill que faça X"                                                                                               | `skill-creator`                                        |
| "criar validador", "escrever script que valida", "rodar lint no X"                                                                                             | `skill-creator`                                        |

**Se bateu no fast-path, vá direto para 0.C.** Não tente "encaixar" um pedido de geração em KB.

#### 0.B — Heurística de 3 perguntas (quando o fast-path não disparou)

Rode na ordem, em voz alta para si mesmo, a heurística de [`.cursor/skills/README.md`](../README.md):

1. **"O usuário precisa *ler* isso para decidir, ou precisa *rodar* isso para produzir?"**
   - Ler → KB (continue para pergunta 2)
   - Rodar → **Skill** → vá para **0.C**

2. **"Quantos consumidores distintos (agents, skills, commands) vão usar esse conteúdo?"**
   - 1 → pode ser interno a uma skill existente. Vá para **0.C** com variante "interno".
   - 2+ → KB (continue para pergunta 3)

3. **"Se eu mudar esse conteúdo, quantos lugares eu tenho que atualizar?"**
   - 1 → ok ficar onde está (variante "interno" em 0.C)
   - 2+ → **KB sem exceção** (duplicação é o antipadrão #1 do projeto). **Apenas nesse caso vá para Passo 1.**

Se o resultado for contraditório entre perguntas, **prevalece a regra 3** (ver `.cursor/skills/README.md`).

#### 0.C — Ação de redirecionamento (auto-delegação)

Quando 0.A ou 0.B concluem que o pedido **não é KB**, execute esta sequência **sem pular etapas**:

1. **Anuncie a decisão** ao usuário em 1-2 frases, citando qual regra disparou:

   > Pelo que você descreveu ("{echo curto do pedido}"), o output é **{artefato / conhecimento interno a uma skill}**, não conhecimento declarativo cross-cutting. Segundo o guia `.cursor/skills/README.md` (regra: {fast-path X / pergunta Y}), isso é escopo de **`{skill-alvo}`**, não de `kb-creator`.

2. **Proponha a delegação explicitamente**, nomeando a skill-alvo:

   > Vou delegar para `{skill-alvo}`. Ok?

3. **Se o usuário confirmar** (ou se o contexto original já for inequívoco — ex.: veio de `/create-skill` ou menciona explicitamente "quero gerar X"), **invoque a skill-alvo lendo o `SKILL.md` dela** (`/home/brugnaroto/.../skills/{skill-alvo}/SKILL.md`) e siga o fluxo daquela skill. **Não continue com os Passos 1-9 do `kb-creator`.**

4. **Se o usuário discordar** e insistir que é KB, peça que ele responda explicitamente: "Quais ≥2 agents/skills/commands vão **ler** esse conteúdo para raciocinar?" Se ele listar ≥2 consumidores concretos **e** o output não é artefato gerado, então siga para Passo 1 **documentando a razão** no `index.md` (seção "Motivação"). Caso contrário, mantenha a recomendação de delegação.

5. **Variante "interno à skill"** (quando 0.B-pergunta-2 ou 0.B-pergunta-3 retornam "1"): não delegue para outra skill; em vez disso, sugira ao usuário **adicionar uma seção no `SKILL.md` da skill que vai consumir esse conteúdo** e pare. Exemplo:

   > Como só 1 skill (`{skill-consumidora}`) vai usar esse conteúdo, criar um KB é overkill. Recomendo adicionar a seção diretamente em `.cursor/skills/{skill-consumidora}/SKILL.md` ou em `references/`. Se futuramente uma 2ª skill precisar disso, aí promovemos para KB.

#### 0.D — Checkpoint antes de ir para o Passo 1

Só prossiga se **todos** forem verdadeiros:

- [ ] Fast-path 0.A **não** disparou (nenhum verbo de geração como intenção principal).
- [ ] Pergunta 1 de 0.B respondeu "ler".
- [ ] Pergunta 2 de 0.B respondeu "2+".
- [ ] Pergunta 3 de 0.B respondeu "2+".
- [ ] Se houve discordância com o usuário, ele listou explicitamente ≥2 consumidores e você vai documentá-los no `index.md`.

Se qualquer item falhou, **volte ao 0.C**. Não tente "dar jeitinho" e seguir.

### Passo 1 — Capture intent

Colete via `AskQuestion` ou conversa:

- **Nome do domínio** (lowercase, kebab-case, 1 palavra preferencialmente, ex: `platform`, `orchestration`, `cost-optimization`).
- **Propósito** (1 frase, ex: "Convenções organizacionais da plataforma M7-DS — naming, layers, auditoria").
- **Consumidores esperados** (lista de agents/skills/commands que vão ler esse KB — mínimo 2, senão Passo 0 deveria ter parado).
- **Fonte principal do conteúdo** (docs oficiais? experiência da squad? RFCs internas? isso determina se MCP-validation vai ajudar muito ou pouco).

### Passo 2 — Scope check contra domínios existentes

Leia [`.cursor/kb/_index.yaml`](../../kb/_index.yaml) e compare o nome proposto e o propósito contra os 10 domínios atuais:

`spark`, `sql-patterns`, `data-modeling`, `data-quality`, `medallion`, `lakehouse` (sub-domains: `iceberg`, `catalog`), `aws` (sub-domains: `lambda`, `glue`), `python`, `testing`, `platform-patterns`.

**Se houver overlap alto com um domínio existente**, proponha **adicionar concept/pattern ao domínio existente** em vez de criar um novo. Exemplos:

- "KB sobre Iceberg branching" → já existe `kb/lakehouse/iceberg/` → propor `kb/lakehouse/iceberg/patterns/branching.md`.
- "KB sobre padrões de retry em Lambda" → já existe `kb/aws/lambda/patterns/` → propor `kb/aws/lambda/patterns/retry.md`.
- "KB sobre convenções de bucket S3 da Localiza" → já existe `kb/platform-patterns/patterns/bucket-and-path-conventions.md` → propor editar o arquivo existente ou adicionar um pattern irmão (ex: `data-transfer-paths.md`), **não** criar `platform/` ou `localiza-conventions/`.
- "KB sobre custos de Athena" → existe `kb/aws/` mas **não** tem sub-domain `athena`; Athena está na descrição do domain `aws` mas sem concepts/patterns dedicados. Se o escopo for grande (custos + tuning + particionamento), justifica sub-domain novo `kb/aws/athena/`. Se for só custos, pode ir como `kb/aws/patterns/athena-costs.md`.

**Se não houver overlap**, justifique por que um novo domínio se encaixa nas categorias existentes ("Core Data Engineering", "Data Design & Quality", "Infrastructure and Platforms", "Development Foundations") e siga para Passo 3.

Mostre o resultado do scope check em tabela antes de seguir. Exemplo **real** de overlap alto (caso concreto que já apareceu no projeto):

```
Intenção:           "criar KB com as convenções de naming e audit columns da Localiza"
Domínio proposto:   platform-conventions (novo)
Overlap detectado:  ALTO
  - platform-patterns: é exatamente a home canônica dessas convenções
    (layer-naming, audit-columns, squad-and-ownership, bucket-and-path-conventions,
    env-and-naming, domain-codes, logging-and-exceptions)
Decisão sugerida:   NÃO criar novo — adicionar concept/pattern em platform-patterns/
Arquivo alvo:       .cursor/kb/platform-patterns/{concepts|patterns}/<novo>.md
Confirma? [sim, adicionar em platform-patterns / quero dom. novo mesmo assim / cancelar]
```

Se o usuário insistir em domínio novo mesmo com overlap alto, peça a ele para listar **explicitamente** o que o KB novo cobriria que `platform-patterns` não cobre — e registre essa justificativa no `index.md` do novo domínio.

### Passo 3 — Scaffold

Crie a estrutura canônica sob `.cursor/kb/{domain}/` (ou dentro do sub-domain se Passo 2 decidir por isso):

```
.cursor/kb/{domain}/
├── index.md              (copiado de _templates/index.md.template)
├── quick-reference.md    (copiado de _templates/quick-reference.md.template)
├── concepts/
│   └── {concept-1}.md    (copiado de _templates/concept.md.template)
└── patterns/
    └── {pattern-1}.md    (copiado de _templates/pattern.md.template)
```

**Regras:**
- Use os templates em `.cursor/kb/_templates/` — **não** reinvente estrutura.
- Substitua placeholders (`{{DOMAIN_DISPLAY_NAME}}`, `{{DOMAIN_DESCRIPTION}}`, etc.) com os valores do Passo 1.
- Mínimo: `index.md`, `quick-reference.md`, 1 concept, 1 pattern. Máximo recomendado por domínio: 6 concepts + 6 patterns (mais do que isso, considere sub-domain).
- Se o domínio precisar de `specs/` ou `reference/`, crie-os também (ver README do KB).

### Passo 4 — Populate (interview loop)

Para cada arquivo criado, conduza um loop de perguntas adaptativas:

**`index.md` (~60 linhas):**
- Propósito (Passo 1, já coletado).
- Concepts e patterns listados (você vai preencher conforme cria).
- Key concepts (3-5, uma frase cada).
- Learning path (beginner/intermediate/advanced — quais arquivos ler em ordem).
- Agent usage (qual agente vai usar quais arquivos — referência ao `kb_domains` de `.cursor/agents/*/`).

**`quick-reference.md` (≤100 linhas):**
- Tabelas de lookup rápido (cheat sheet).
- Tradeoffs resumidos em tabela.
- Gotchas ("quando usar X vs Y").

**Cada `concept.md` (≤150 linhas):**
- "O que é" (1 parágrafo).
- "Por que importa" (motivação / quando encontrar).
- "Como funciona" (explicação, não prescrição).
- Exemplo ilustrativo curto.
- Referências externas (docs oficiais, citar versão).

**Cada `pattern.md` (≤200 linhas):**
- "Quando usar".
- "Como fazer" (passo a passo).
- **Código funcional de produção** (não hipotético — deve poder ser copiado e adaptado).
- Trade-offs e alternativas.
- Testes ou validação (se aplicável).

**Validação de limites e estrutura (após cada arquivo preenchido):**

Antes de avançar para o próximo arquivo do loop, valide o arquivo recém-preenchido:

- **Limites de linha** (hard cap do `_index.yaml`):
  - `quick-reference.md` ≤ 100 linhas
  - `concepts/*.md` ≤ 150 linhas
  - `patterns/*.md` ≤ 200 linhas
  - `specs/*.yaml` e `reference/*.md` sem limite
- **Frontmatter presente** quando aplicável (specs YAML precisam de frontmatter de identificação).
- **Cross-refs válidas** (links relativos entre arquivos devem existir).
- **Nenhum placeholder `{{...}}` restante** do template.

Se algum check falhar, corrija **antes** de passar para o próximo arquivo. Não acumule débito.

> **Nota:** na Fase 2 do plano haverá `scripts/validate_kb.py` bundled. Na bootstrap (esta iteração), rode as checagens manualmente via `rg '\{\{' .cursor/kb/{domain}/` e `wc -l .cursor/kb/{domain}/**/*.md`.

### Passo 5 — MCP-validate

Para cada concept/pattern criado:

1. Rode ≥1 query MCP relevante (para domínios técnicos: docs oficiais do produto; para convenções internas: MCP silencia e está tudo bem — a confidence vem da revisão humana).
2. Anote o resultado na Agreement Matrix:

| KB content vs MCP | AGREES | DISAGREES | SILENT |
|-------------------|--------|-----------|--------|
| HAS PATTERN | HIGH (0.95) | CONFLICT (0.50) — **revisar** | MEDIUM (0.75) |
| SILENT | MCP-ONLY (0.85) | N/A | LOW (0.50) |

3. Anexe o score a cada concept/pattern no `_index.yaml` (Passo 6).
4. Se qualquer arquivo ficar com CONFLICT (0.50), **pare** e peça revisão humana antes de registrar.

> **Nota:** na Fase 2 haverá `scripts/mcp_validate.py`. Na bootstrap, anote os scores manualmente em uma tabela apresentada ao usuário.

### Passo 6 — Register no `_index.yaml`

Adicione a entrada do novo domínio ao `.cursor/kb/_index.yaml` sob `domains:`. Siga o padrão dos domínios existentes:

```yaml
  {domain}:
    name: {domain}
    description: "{one-line description do Passo 1}"
    path: {domain}/
    entry_points:
      index: index.md
      quick_reference: quick-reference.md
    concepts:
      - name: {concept-1}
        path: concepts/{concept-1}.md
        confidence: {score do Passo 5}
    patterns:
      - name: {pattern-1}
        path: patterns/{pattern-1}.md
        confidence: {score do Passo 5}
```

Atualize também `last_updated` no topo do arquivo e, se o domínio é consumido por agentes, adicione o `kb_domains` frontmatter aos agentes relevantes em `.cursor/agents/*/`.

### Passo 7 — Quality gate (checklist final)

Antes de declarar o domínio pronto, confirme **cada item**:

- [ ] Passos 0–6 completos (0 não pulado, 5 sem CONFLICT pendente).
- [ ] `index.md`, `quick-reference.md`, ≥1 concept, ≥1 pattern existem.
- [ ] Todos os arquivos respeitam limites de linha (100 / 150 / 200).
- [ ] Nenhum `{{placeholder}}` restante.
- [ ] Cross-refs (`[concepts/X](concepts/X.md)`) resolvem (links relativos apontam para arquivos existentes).
- [ ] Entry no `_index.yaml` válida (lint YAML ok).
- [ ] `last_updated` do `_index.yaml` atualizado.
- [ ] MCP-validated date anotado no `index.md`.
- [ ] Confidence scores atribuídos a todos os concepts/patterns.
- [ ] Pelo menos 1 agente tem o domínio em seu `kb_domains` frontmatter (ou está documentado por que nenhum agente consome ainda).

Se algum item falhar, **volte ao passo correspondente**. Não declare pronto com débito.

### Passo 8 — (Opcional) Eval loop

Full-symmetry com `skill-creator`. Execute apenas quando o usuário pedir explicitamente ou quando o domínio for consumido por ≥3 agentes (alto leverage justifica o esforço).

Gere 3-5 test prompts que **agentes** fariam para consultar esse KB (ex.: "qual o padrão da Localiza para nomear buckets de layer raw?", "como habilitar branching em uma tabela Iceberg com Glue Catalog?"). Salve em `.cursor/skills/kb-creator/evals/evals.json` no formato esperado pelo `run_eval.py`.

Rode via:

```
python -m scripts.run_eval \
  --skill-path .cursor/skills/kb-creator \
  --eval-set .cursor/skills/kb-creator/evals/evals.json
```

> Script `run_eval.py` vive em `.cursor/skills/skill-creator/scripts/` — **reutilize, não copie**. Aponte `--skill-path` para `.cursor/skills/kb-creator` mas o binário vem do `skill-creator`.

Use `.cursor/skills/skill-creator/eval-viewer/generate_review.py --static` para gerar um review HTML estático para revisão humana dos resultados.

Critério de sucesso sugerido: pass rate ≥ 80% (agentes conseguem responder corretamente consultando o KB).

### Passo 9 — (Opcional) Description optimization

Execute apenas quando o usuário pedir, ou quando o Passo 8 revelar que agentes **não** estão roteando para este KB apesar de ele ter a resposta. O objetivo é otimizar o frontmatter `description` do `index.md` para melhorar triggering.

A pergunta que se está otimizando é:

> "Agentes conseguem saber **quando** devem consultar esse KB lendo apenas essa descrição?"

Rode `improve_description.py` (em `.cursor/skills/skill-creator/scripts/`) contra o frontmatter `description` **do próprio `index.md`** do KB:

```
python -m scripts.improve_description \
  --target .cursor/kb/{domain}/index.md \
  --eval-set .cursor/skills/kb-creator/evals/trigger-eval-{domain}.json \
  --model {model-id}
```

Revise as sugestões e aplique manualmente ao `index.md` (não aceite edições automáticas sem revisão — a descrição afeta routing em todo o projeto).

## Integração com outras skills/commands

- **`/create-kb <domain>` slash command** invoca esta skill com `{domain}` pré-preenchido no Passo 1.
- **`skill-creator`** redireciona para esta skill quando detecta que a intenção do usuário é documentar conhecimento, não gerar artefato.
- **Agentes em `.cursor/agents/*/`** consomem o KB criado via seu campo `kb_domains` — atualize-o no Passo 7.

## Quando **não** usar esta skill

- Se o output é um **artefato gerado** (código, YAML, diagrama, scaffolding) → use `skill-creator` (para criar uma nova skill) ou a skill específica já existente (`etl-scaffolding`, `data-contracts-builder`, `excalidraw-diagram`, `spark-iceberg-fixtures`, `visual-explainer`).
- Se o conteúdo só vai ser consumido por **1 agente/skill** → fica interno ao `SKILL.md` ou ao agente. Não promova para KB.
- Se o conteúdo já existe em algum dos 10 domínios (mesmo parcialmente) → **adicione concept/pattern** ao domínio existente, não crie novo.
- Se é template Jinja2, script executável ou conftest — isso é scaffolding, não conhecimento. Fica na skill.

Em dúvida, leia [`.cursor/skills/README.md`](../README.md) e rode a heurística de 3 perguntas.

## Referências

- [`.cursor/skills/README.md`](../README.md) — Skill vs KB: guia de decisão (leia no Passo 0).
- [`.cursor/kb/README.md`](../../kb/README.md) — KB-First Architecture, Agreement Matrix, domain structure.
- [`.cursor/kb/_index.yaml`](../../kb/_index.yaml) — Registry machine-readable dos 10 domínios.
- [`.cursor/kb/_templates/`](../../kb/_templates/) — Templates oficiais (use no Passo 3, **não copie**).
- [`.cursor/skills/skill-creator/SKILL.md`](../skill-creator/SKILL.md) — Skill simétrica (gera skill; esta gera KB).
- [`.cursor/agents/README.md`](../../agents/README.md) — Como agentes declaram `kb_domains`.

## Idioma

SKILL.md em **PT-BR** para consistência com `etl-scaffolding` e `data-contracts-builder` (skills locais da plataforma M7-DS). Conteúdo dos KBs gerados segue a convenção do domínio (tipicamente EN para domínios técnicos globais, PT-BR para domínios internos da Localiza).
