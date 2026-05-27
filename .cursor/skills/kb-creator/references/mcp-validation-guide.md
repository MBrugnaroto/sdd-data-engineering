# MCP Validation Guide — referência para `kb-creator`

> Como rodar MCP-validation no Passo 5 do [`SKILL.md`](../SKILL.md) e como mapear o resultado para o `confidence` score de cada concept/pattern no `_index.yaml`.

A Agreement Matrix (ver [`.cursor/kb/README.md`](../../../kb/README.md) e [`kb-schemas.md`](kb-schemas.md)) define **o quê** anotar. Este guia define **como** chegar ao dado.

---

## 1. Quando MCP-valida — e quando não

MCP-validation agrega valor **quando há uma fonte externa estruturada** que cobre o domínio. Não agrega quando o KB descreve convenções puramente internas.

| Domínio | MCP ajuda? | Fonte primária esperada |
|---------|------------|-------------------------|
| `spark`, `sql-patterns`, `python`, `testing` | **Muito** | Docs oficiais (Spark, Python, pytest) via MCP |
| `lakehouse/iceberg`, `aws/glue`, `aws/lambda` | **Muito** | Docs oficiais (Iceberg spec, AWS) via MCP |
| `data-modeling`, `medallion` | **Parcial** | Livros canônicos (Kimball, Inmon) e blogs de referência — MCP pode ter cobertura parcial |
| `data-quality` | **Parcial** | Docs GE, Soda, ODCS spec via MCP |
| Domínios internos (ex.: `platform` com convenções M7-DS) | **Pouco** | MCP vai silenciar — score vem de revisão humana, default 0.85 MCP-ONLY não aplica |

**Regra prática:** se a fonte primária do conteúdo é "experiência da squad" ou "RFC interna", MCP-SILENT é o outcome esperado — e isso **não é problema** desde que você documente a origem no `index.md` do domínio.

---

## 2. Fluxo por concept/pattern

Para cada arquivo criado no Passo 4 do `SKILL.md`, execute este loop:

```text
1. Identifique a afirmação central do arquivo
   (ex.: "Iceberg v3 suporta DEFAULT values em colunas")

2. Formule 1-3 queries MCP que testam essa afirmação
   (ex.: "What is supported in Iceberg v3 spec regarding default column values?")

3. Rode a(s) query(ies) via MCP do agente

4. Classifique o resultado em uma das 3 células:
   - AGREES     → MCP confirma a afirmação
   - DISAGREES  → MCP contradiz a afirmação
   - SILENT     → MCP não tem cobertura do tópico

5. Derive o confidence score via Agreement Matrix:
   HAS PATTERN + AGREES    = 0.95
   HAS PATTERN + DISAGREES = 0.50  ← BLOQUEIA Passo 7
   HAS PATTERN + SILENT    = 0.75  (elevar a 0.85 se fonte interna é sólida)
   SILENT      + AGREES    = 0.85  (MCP-ONLY — só se KB não tem pattern ainda)

6. Se CONFLICT (0.50), pare, registre a divergência e peça revisão humana
   antes de continuar. NÃO registre no _index.yaml enquanto estiver em conflict.
```

---

## 3. Como formular queries boas

A query precisa **testar a afirmação central**, não validar o tema genericamente. Queries ruins geram SILENT falso ou AGREES falso.

| ❌ Query ruim | ✅ Query boa | Porquê |
|--------------|-------------|--------|
| "O que é Apache Iceberg?" | "Does Apache Iceberg v3 spec support DEFAULT column values?" | A primeira testa existência; a segunda testa a claim do KB |
| "Lambda best practices" | "What is the recommended timeout for a Lambda function processing S3 events under 100MB?" | Quanto mais específica, mais útil a resposta para scoring |
| "PySpark performance" | "When should AQE adaptive coalescing be preferred over manual `repartition()`?" | Pega trade-off específico que o pattern documenta |

**Regra:** a query deve ter uma resposta que **ou** confirma **ou** contradiz **ou** mostra que MCP silencia. Se a resposta é "depende", reformule.

---

## 4. Documentando o resultado

Durante o Passo 5, apresente ao usuário uma tabela de validação antes de seguir para o Passo 6:

```text
Arquivo                              Query MCP                           Resultado   Score
-----------------------------------  ----------------------------------  ---------  -----
concepts/format-spec.md              Iceberg v3 supports DEFAULT?         AGREES     0.95
concepts/glue-catalog.md             Glue REST catalog GA status?         SILENT     0.75
patterns/branching.md                Iceberg branching requires v2+?      AGREES     0.95
patterns/cost-estimator.md           Athena pricing per TB scanned?       DISAGREES  0.50 ⚠
```

Qualquer linha com `⚠` (CONFLICT) **bloqueia** o Passo 6. Opções:

1. Corrigir o conteúdo do KB e re-rodar a query.
2. Documentar a divergência no próprio arquivo (seção "Known MCP conflicts") e baixar score para 0.75 (MEDIUM) com justificativa.
3. Remover a claim do KB se não for possível resolver.

---

## 5. Onde guardar o resultado

- **Confidence por arquivo:** anotado no `_index.yaml` no Passo 6.
- **Data de validação:** anotada no frontmatter `mcp_validated: YYYY-MM-DD` do `index.md` do domínio.
- **Detalhes da validação:** **não** versionar como artefato separado. Se precisar de trilha de auditoria, a skill pode escrever em `.cursor/sdd/reports/kb-validation-{domain}-{date}.md` (fora do KB).

---

## 6. Script automatizado

[`scripts/mcp_validate.py`](../scripts/mcp_validate.py) automatiza o loop das seções 2 e 4:

```bash
python .cursor/skills/kb-creator/scripts/mcp_validate.py \
  --domain {domain} \
  --kb-root .cursor/kb \
  --output markdown
```

**Modo de operação esperado:**

1. Lê cada concept/pattern do domínio.
2. Extrai a(s) afirmação(ões) central(is) (via heading ou frontmatter `claim:`).
3. Emite as queries sugeridas para o agente rodar via MCP.
4. Coleta os resultados classificados pelo agente.
5. Produz a tabela da seção 4 pronta para revisão.

O script **não chama MCP diretamente** — ele orquestra as queries para que o agente orquestrador (que tem acesso MCP) as execute. Isso mantém a skill portável entre agentes diferentes.

---

## 7. Re-validação periódica

Domínios existentes também precisam ser re-validados quando:

- A spec externa subjacente muda de versão (ex.: Iceberg v3 → v4).
- MCP indexa nova fonte que antes silenciava.
- Passa-se mais de **6 meses** desde a última `mcp_validated` date.

Comando:

```bash
python .cursor/skills/kb-creator/scripts/mcp_validate.py \
  --domain {domain} \
  --since 180d
```

Resultado: lista de arquivos cuja validação está stale, com sugestão de queries para re-rodar.

---

## 8. Troubleshooting

| Sintoma | Causa provável | Ação |
|---------|----------------|------|
| Todos os arquivos ficam SILENT | Query genérica demais OU domínio realmente interno | Reformular queries (seção 3) ou aceitar MCP-ONLY se aplicável |
| CONFLICT massivo (>50% dos arquivos) | KB foi escrito antes da spec atual; versão desatualizada | Revisar fonte do conteúdo; provavelmente precisa de re-escrita |
| AGREES em tudo mas domínio é notoriamente controverso | Queries muito fáceis (tautologia) | Endurecer queries — testar trade-offs e edge cases, não fatos óbvios |
| `mcp_validated` date não fica coerente entre arquivos | Validação parcial em múltiplos dias | Definir data = última validação **do domínio todo** no `index.md` |

---

## Referências

- [`.cursor/kb/README.md`](../../../kb/README.md) — Agreement Matrix (fonte).
- [`kb-schemas.md`](kb-schemas.md) — onde o score aterra (`_index.yaml`).
- [`localiza-domain-heuristics.md`](localiza-domain-heuristics.md) — quando MCP-validation não se aplica (domínios internos).
- [`scripts/mcp_validate.py`](../scripts/mcp_validate.py) — automação do loop.
