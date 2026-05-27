# kb-creator eval runs

Resultados do eval de triggering da skill `kb-creator`, rodado contra o `cursor-agent` CLI.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `run-<DATE>-cursor.json` | Saída JSON bruta do `run_eval_cursor.py` (stdout) |
| `run-<DATE>-cursor.stderr` | Log verbose com linhas pass/fail por query (stderr) |

## Eval set

Ver `../trigger-eval.json` — lista flat de `{query, should_trigger}` derivada da metadata rica em `../evals.json`. Mapping:

| ID | Nome | should_trigger |
|---|---|---|
| 1 | document-lambda-retry-patterns | `true` |
| 2 | new-athena-cost-domain | `true` |
| 3 | near-miss-iceberg-branching-existing-domain | `true` (skill dispara; decisão de reaproveitar domínio é interna) |
| 4 | near-miss-artifact-generation-route-to-skill-creator | `false` (deve rotear pra `etl-scaffolding`, não disparar kb-creator) |
| 5 | new-platform-domain-localiza-conventions | `true` |

## Resultado atual: 2026-04-20 (cursor-agent, Sonnet 4)

**5/5 PASS · pass rate 100%** (critério do plano: ≥80%)

| ID | Query (truncada) | Esperado | Observado | Pass |
|---|---|---|---|---|
| 1 | `quero documentar padrões de retry em Lambda…` | trigger | 2/2 | PASS |
| 2 | `preciso de um KB sobre custos de Athena…` | trigger | 2/2 | PASS |
| 3 | `criar documentação sobre Iceberg branching…` | trigger | 2/2 | PASS |
| 4 | `quero gerar código boilerplate pra um ETL Glue…` | NÃO trigger | 0/2 | PASS |
| 5 | `documentar convenções de naming de buckets…` | trigger | 2/2 | PASS |

Com 2 runs por query (total 10 invocações) a confiança não é tão alta quanto 3 runs, mas o sinal é consistente: as 3 queries-gatilho dispararam em **todas** as 6 runs, e a query de artifact-generation não disparou em nenhuma das 2 runs.

## Iteração 3 — cleanup final de `kb-architect` (2026-04-20)

Fechamento da Fase 5 do plano. Eval continua em **5/5 PASS (100%)**; esta iteração focou em limpar as últimas referências ao agent legado `kb-architect` e fechar todos os itens do critério de aceite.

Mudanças:

- Removido `.cursor/agents/architect/kb-architect.md` (agent legado substituído pela skill `kb-creator`).
- `.cursor/agents/README.md`: contagem `29 → 28 agents`; categoria `Architect 5 → 4`; nota apontando a skill `kb-creator` como dona do KB scaffolding.
- `CLAUDE.md`: contagens `29 → 28`; árvore de diretórios `architect/ 5 → 4`; "29 of 58 agents retained" → "28 of 58".
- `plugin/README.md`: contagens `29 → 28`; removido `kb-architect` da linha de Architect agents.
- `grep -rn "kb-architect" .` está vazio (critério do plano: "Nenhuma referência a `kb-architect` restante no repo — grep limpo" ✔).

`validate_kb.py --all` reporta 3/9 domínios OK e 6/9 com violações de line-limit **pré-existentes** (introduzidas nos commits que populate-aram os domínios a partir do AgentSpec: `d8ad31a`, `2d86258`, `90e6141`). Não são regressões introduzidas pela Fase 5 — o critério do plano é "validate_kb.py passa nos 9 domínios existentes (não introduzimos regressão)" e o baseline pré-phase5 tinha exatamente as mesmas falhas.

## Iteração 2 — description otimizada (2026-04-20)

**5/5 PASS · pass rate 100%** com description **47% menor** (576 vs 1098 chars).

Proposta gerada via `scripts/improve_description_cursor.py` (variante local do `skill-creator/scripts/improve_description.py`, adaptada para `cursor-agent -p`). Validada com re-run do eval completo.

| ID | Query (truncada) | Esperado | Observado | Pass |
|---|---|---|---|---|
| 1 | `quero documentar padrões de retry em Lambda…` | trigger | 2/2 | PASS |
| 2 | `preciso de um KB sobre custos de Athena…` | trigger | 2/2 | PASS |
| 3 | `criar documentação sobre Iceberg branching…` | trigger | 2/2 | PASS |
| 4 | `quero gerar código boilerplate pra um ETL Glue…` | NÃO trigger | 0/2 | PASS |
| 5 | `documentar convenções de naming de buckets…` | trigger | 2/2 | PASS |

Arquivos:

- `run-2026-04-20-cursor.json` — baseline (description original, 1098 chars)
- `run-2026-04-20-cursor-improved.json` — com description otimizada (576 chars)
- `../improve-logs/proposal-iter1.json` — proposta bruta do cursor-agent + histórico de atempts
- `../improve-logs/improve_iter_1.json` — transcript completo (prompt + resposta) do call ao cursor-agent

### Como reproduzir a otimização

```bash
python3 .cursor/skills/kb-creator/scripts/improve_description_cursor.py \
  --eval-results .cursor/skills/kb-creator/evals/results/run-2026-04-20-cursor.json \
  --skill-path .cursor/skills/kb-creator \
  --model sonnet-4 \
  --log-dir .cursor/skills/kb-creator/evals/improve-logs \
  --verbose
```

Depois: swap do campo `description` no frontmatter do `SKILL.md` e re-run do `run_eval_cursor.py`. Se pass rate manteve ou subiu → mantém. Se regrediu → rollback.

### Validação qualitativa do near-miss #1

Além de medir triggering, no dump salvo em `/tmp/cursor-eval-debug/real-query-01.jsonl` o modelo:

1. Leu `SKILL.md` (trigger detectado)
2. Executou o fluxo da skill: Passo 0 (heurística) → Passo 1 (capture intent) → Passo 2 (scope check)
3. Leu `_index.yaml` e detectou overlap ALTO com `aws/lambda/patterns/error-handling.md`
4. Propôs adicionar `aws/lambda/patterns/retry-patterns.md` em vez de criar domínio novo — exatamente o `expected_behavior` do eval #1

Isso confirma que o comportamento interno da skill funciona, não só o triggering.

## Como reproduzir

Do repo root:

```bash
python3 .cursor/skills/kb-creator/scripts/run_eval_cursor.py \
  --eval-set .cursor/skills/kb-creator/evals/trigger-eval.json \
  --skill-path .cursor/skills/kb-creator \
  --num-workers 2 \
  --runs-per-query 2 \
  --timeout 180 \
  --model sonnet-4 \
  --verbose \
  > .cursor/skills/kb-creator/evals/results/run-$(date +%Y-%m-%d)-cursor.json \
  2> .cursor/skills/kb-creator/evals/results/run-$(date +%Y-%m-%d)-cursor.stderr
```

Pra inspeção de schema (uma query, dump bruto):

```bash
python3 .cursor/skills/kb-creator/scripts/run_eval_cursor.py \
  --eval-set .cursor/skills/kb-creator/evals/trigger-eval.json \
  --skill-path .cursor/skills/kb-creator \
  --dump-events /tmp/cursor-eval-dump.jsonl \
  --verbose
```

## Por que existem dois scripts (run_eval.py vs run_eval_cursor.py)

- `skill-creator/scripts/run_eval.py` **só funciona com `claude` CLI** (Claude Code). Ele escreve um command file em `.claude/commands/` pra injetar a skill no contexto do modelo e faz parse do schema stream-json específico do Anthropic (`stream_event` / `content_block_start` / `content_block_delta`).
- `kb-creator/scripts/run_eval_cursor.py` é o adaptador pra `cursor-agent`. Diferenças:
  - Descoberta de skill: cursor-agent lê automaticamente `.cursor/skills/` — não cria command file
  - Schema: eventos `tool_call` com `subtype: started|completed` e estrutura `tool_call.readToolCall.args.path` (ver `_event_signals_skill_trigger`)
  - Env scrub: remove `CURSOR_AGENT`, `CURSOR_TRACE_ID`, `VSCODE_*` antes do spawn — sem isso, cursor-agent bloqueia silenciosamente invocações aninhadas
  - Modelo default: `sonnet-4` (o default `Composer 2 Fast` não consulta skills de forma confiável em queries complexas)

## Pré-requisitos

- `cursor-agent` CLI no PATH
- `cursor-agent status` reporta "Logged in"
- A skill precisa existir em `.cursor/skills/<name>/` antes da execução (cursor-agent só enxerga skills presentes em disco)
- Recomendado: rodar do terminal do repositório, fora de uma sessão cursor-agent interativa (embora o script faça env scrubbing pra funcionar aninhado também)
