# KB Schemas — referência para `kb-creator`

> Referência consolidada dos schemas, limites e pontuações usados para criar e registrar um novo KB domain em `.cursor/kb/`. Esta página é citada pelo Passo 3 (Scaffold), Passo 5 (MCP-validate) e Passo 6 (Register) do [`SKILL.md`](../SKILL.md).

A fonte de verdade **operacional** é [`.cursor/kb/_index.yaml`](../../../kb/_index.yaml). Esta referência apenas **descreve** o schema — quando houver divergência, o `_index.yaml` vence.

---

## 1. Layout canônico de um KB domain

```text
.cursor/kb/{domain}/
├── index.md                  # obrigatório — overview + navegação
├── quick-reference.md        # obrigatório — cheat sheet (≤100 linhas)
├── concepts/                 # obrigatório — ≥1 arquivo
│   ├── {concept-a}.md        # ≤150 linhas
│   └── {concept-b}.md
├── patterns/                 # obrigatório — ≥1 arquivo
│   ├── {pattern-a}.md        # ≤200 linhas
│   └── {pattern-b}.md
├── specs/                    # opcional — YAMLs machine-readable, sem limite
│   └── {spec-a}.yaml
└── reference/                # opcional — referências longas, sem limite
    └── {ref-a}.md
```

**Sub-domains** (ex.: `aws/lambda/`, `aws/glue/`, `lakehouse/iceberg/`, `lakehouse/catalog/`) seguem o mesmo layout **aninhado** dentro do domínio pai. Ver `aws` e `lakehouse` em `_index.yaml` para exemplos completos.

---

## 2. Limites de linha (hard caps)

Definidos em `_index.yaml > limits`. **Fonte única de verdade.**

| Tipo de arquivo | Limite padrão | Enforcement |
|-----------------|---------------|-------------|
| `quick-reference.md` | 100 | `scripts/validate_kb.py` |
| `concepts/*.md` | 150 | `scripts/validate_kb.py` |
| `patterns/*.md` | 200 | `scripts/validate_kb.py` |
| `specs/*.yaml` | sem limite | n/a |
| `reference/*.md` | sem limite | n/a |
| `index.md` | sem limite (recomendado ~60-80) | convenção |

Se um arquivo exceder o limite, a opção correta é **quebrar em múltiplos arquivos** (vários concepts ou patterns), **não** aumentar o limite.

---

## 3. Schema de entrada em `_index.yaml`

Schema mínimo que todo domínio novo **precisa** ter (Passo 6 do SKILL.md):

```yaml
domains:
  {domain}:
    name: {domain}                        # obrigatório — identificador (kebab-case)
    description: "{one-liner}"            # obrigatório — 1 frase curta, aparece em routing
    path: {domain}/                       # obrigatório — relativo a .cursor/kb/
    entry_points:
      index: index.md                     # obrigatório
      quick_reference: quick-reference.md # obrigatório
    concepts:                             # obrigatório — ≥1 entrada
      - name: {concept-a}
        path: concepts/{concept-a}.md
        confidence: 0.90                  # ver seção 4
    patterns:                             # obrigatório — ≥1 entrada
      - name: {pattern-a}
        path: patterns/{pattern-a}.md
        confidence: 0.90
    specs:                                # opcional
      - name: {spec-a}
        path: specs/{spec-a}.yaml
        confidence: 0.90
    sub_domains:                          # opcional — ver aws/ e lakehouse/
      {sub}:
        name: {sub}
        path: {sub}/
        entry_points:
          index: {sub}/index.md
        concepts: [...]
        patterns: [...]
```

**Regras:**

- `name` do domínio **deve** ser igual à chave do mapa (`{domain}: name: {domain}`).
- `path` sempre termina com `/`.
- Todos os `path` de concepts/patterns/specs **devem** existir em disco. `scripts/validate_kb.py --registry` detecta paths quebrados.
- `description` aparece para agentes durante routing — tratar como **copy de produto**, não placeholder.
- Atualizar `last_updated` no topo do `_index.yaml` **sempre** que adicionar ou editar um domínio.

---

## 4. Confidence scoring (Agreement Matrix)

Cada concept/pattern leva um `confidence` numérico [0.0–1.0] derivado da Agreement Matrix em [`.cursor/kb/README.md`](../../../kb/README.md):

|                   | MCP AGREES       | MCP DISAGREES          | MCP SILENT       |
|-------------------|------------------|------------------------|------------------|
| **KB tem pattern**| HIGH `0.95`      | CONFLICT `0.50`        | MEDIUM `0.75`    |
| **KB silente**    | MCP-ONLY `0.85`  | n/a                    | LOW `0.50`       |

**Mapeamento operacional:**

| Situação | Score sugerido |
|----------|----------------|
| Conteúdo alinha com docs oficiais MCP-consultadas e com experiência da squad | 0.95 |
| Conteúdo alinha com uma fonte (docs **ou** squad) e a outra é silente | 0.90 |
| Conteúdo vem **só** de convenções internas (MCP silente esperado) | 0.85 |
| Conteúdo tem divergência entre KB e MCP não resolvida | **0.50 — bloqueia Passo 7** |

Scores `< 0.85` **não devem** ser registrados sem revisão humana (ver Passo 5 do `SKILL.md`).

`mcp_validated` date é anotada **no `index.md`** do domínio, não no `_index.yaml`, seguindo a convenção dos domínios existentes.

---

## 5. Frontmatter esperado nos arquivos gerados

Os templates em [`.cursor/kb/_templates/`](../../../kb/_templates/) já trazem a estrutura correta. Abaixo o mínimo esperado por tipo — útil se for escrever a mão ou auditar:

**`index.md`:**

```yaml
---
domain: {domain}
mcp_validated: YYYY-MM-DD
kb_version: 1.0
---
```

**`quick-reference.md`, `concepts/*.md`, `patterns/*.md`:**

Frontmatter é **opcional**. Se presente, deve conter ao menos `title` e `type` (`concept` | `pattern` | `quick-reference`).

**`specs/*.yaml`:**

Frontmatter YAML nativo. Deve ter campos de identificação (`name`, `version`, `description`) no topo.

---

## 6. Categorias de domínio (classificação)

Ao registrar, o domínio deve se encaixar em uma das 4 categorias do `_index.yaml` (usadas para navegação no `kb/README.md`):

| Categoria | Domínios atuais | Quando encaixar aqui |
|-----------|-----------------|----------------------|
| **Core Data Engineering** | `spark`, `sql-patterns` | Linguagens/engines de transformação de dados |
| **Data Design & Quality** | `data-modeling`, `data-quality`, `medallion` | Modelagem, contratos, camadas arquiteturais |
| **Infrastructure & Platforms** | `lakehouse`, `aws` | Table formats, catalogs, cloud providers |
| **Development Foundations** | `python`, `testing` | Fundamentos de dev que todo agente pode precisar |

Se o domínio não se encaixa em nenhuma → sinal de que escopo está errado (provavelmente deveria ser sub-domain de um existente, ou skill). Voltar ao Passo 2.

---

## 7. Validação automática

| Script | Valida |
|--------|--------|
| [`scripts/validate_kb.py`](../scripts/validate_kb.py) | Estrutura, limites de linha, placeholders residuais, cross-refs, coerência com `_index.yaml` |
| [`scripts/mcp_validate.py`](../scripts/mcp_validate.py) | Queries MCP por arquivo, anota confidence na Agreement Matrix |
| [`scripts/register_domain.py`](../scripts/register_domain.py) | Adiciona/atualiza entrada em `_index.yaml` preservando ordem e comentários |

Nenhum desses scripts duplica os de [`.cursor/skills/skill-creator/scripts/`](../../skill-creator/scripts/) — quando precisar de eval loop ou description optimization, chame direto os scripts da `skill-creator` (Passos 8-9 do SKILL.md).

---

## 8. Checklist de conformidade (usado pelo Passo 7 — Quality gate)

- [ ] Domínio segue layout canônico da seção 1.
- [ ] Todos os arquivos respeitam limites da seção 2.
- [ ] Entrada no `_index.yaml` contém **todos** os campos obrigatórios da seção 3.
- [ ] Todo concept/pattern tem `confidence` ≥ 0.85 (seção 4).
- [ ] Nenhum `{{placeholder}}` de template restante.
- [ ] Cross-refs relativos resolvem.
- [ ] `last_updated` do `_index.yaml` atualizado.
- [ ] `mcp_validated` date anotada no `index.md`.
- [ ] Domínio se encaixa em uma das 4 categorias da seção 6.
- [ ] Pelo menos 1 agente em `.cursor/agents/*/` declara o domínio em `kb_domains` **ou** está documentado por que nenhum consome ainda.

---

## Referências

- [`.cursor/kb/_index.yaml`](../../../kb/_index.yaml) — fonte de verdade do registry.
- [`.cursor/kb/README.md`](../../../kb/README.md) — KB-First Architecture, Agreement Matrix, estrutura.
- [`.cursor/kb/_templates/`](../../../kb/_templates/) — templates oficiais (não duplicar).
- [`mcp-validation-guide.md`](mcp-validation-guide.md) — como rodar MCP queries por domínio.
- [`localiza-domain-heuristics.md`](localiza-domain-heuristics.md) — heurísticas de "novo domínio vs adicionar a existente".
