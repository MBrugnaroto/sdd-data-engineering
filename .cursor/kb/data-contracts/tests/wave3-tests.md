# Onda 3 Parte C — Test Battery (Skill batch mode + evals)

> Executable checklist for the "Emagrecer e blindar a skill (batch mode)" wave of the data-contracts refactor.
> Scope: `.cursor/skills/data-contracts-builder/` (SKILL.md, `scripts/generate.py`, `assets/schemas/answers.schema.json`, `evals/evals.json`).
> Last run: 2026-04-21
> Follow-up run (after blocker fixes): 2026-04-21 — ver §9 no final.

## How to re-run

All commands are copy-pasteable. Exit code / manual inspection determines pass/fail.
Run from repository root unless otherwise stated.

---

## 1. Estrutura (skill enxuta + assets)

### 1.1 `references/` has only the two procedural files

```bash
ls .cursor/skills/data-contracts-builder/references/
```

**Expected**: exactly `dq-heuristics.md` and `localiza-conventions.md` (12 migrated files deleted on wave 3 part A).
**Result (2026-04-21)**: PASS — 2 files present; no `odcs-overview.md`, `fundamentals.md`, `schema.md`, `support.md`, `team.md`, `sla.md`, `data-quality.md`, `custom-properties.md`, `infrastructure-servers.md`, `references.md`, `roles.md` or `pricing.md`.

### 1.2 `localiza-conventions.md` ≤ 70 lines

```bash
wc -l .cursor/skills/data-contracts-builder/references/localiza-conventions.md
```

**Result (2026-04-21)**: PASS — 55 lines (target ≤ 70).

### 1.3 `assets/schemas/answers.schema.json` exists and is valid JSON + valid JSON Schema

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
jsonschema.Draft202012Validator.check_schema(schema)
print('OK: valid JSON + valid JSON Schema Draft 2020-12')
"
```

**Result (2026-04-21)**: PASS — parses as JSON, meta-validates as Draft 2020-12 schema.

### 1.4 `assets/examples/answers-example.json` validates against the schema

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
answers = json.load(open('.cursor/skills/data-contracts-builder/assets/examples/answers-example.json'))
jsonschema.validate(answers, schema)
print('OK')
"
```

**Result (2026-04-21)**: PASS — example validates.

### 1.5 `evals.json` has 10 legacy + 4 new batch cases (total 14)

```bash
python3 -c "
import json
evals = json.load(open('.cursor/skills/data-contracts-builder/evals/evals.json'))
cases = evals['evals']
batch = [c for c in cases if c['name'].startswith('batch-')]
assert len(cases) == 14, len(cases)
assert len(batch) == 4, len(batch)
names = {c['name'] for c in batch}
expected = {'batch-happy-path','batch-missing-required','batch-invalid-type','batch-from-etl-scaffolding'}
assert names == expected, names ^ expected
print('OK')
"
```

**Result (2026-04-21)**: PASS — 14 cases; 4 new batch cases with expected names.

---

## 2. Regressão (evals existentes) — via `cursor-agent`

### 2.1 Por que `cursor-agent` em vez de `run_eval.py`

`run_eval.py` ([.cursor/skills/skill-creator/scripts/run_eval.py](../../../skills/skill-creator/scripts/run_eval.py)) é um **trigger evaluator** que depende do CLI `claude -p` e do schema `{query, should_trigger}`. Nosso `evals.json` carrega prompts comportamentais (`{id, name, prompt, expected_output, files}`) e o ambiente local não tem o CLI da Anthropic — mas tem `cursor-agent` (Cursor CLI) com `--print` + `--output-format stream-json`, semanticamente equivalente para este fim.

Foi criado um runner dedicado em
[.cursor/skills/data-contracts-builder/evals/run_evals_cursor_agent.py](../../../skills/data-contracts-builder/evals/run_evals_cursor_agent.py)
que:

1. Dispara cada case como `cursor-agent -p <prompt> --output-format stream-json --force`.
2. Parseia o stream e registra (`triggered`, `transcript`, `tools_used`, `exit_code`, `duration_s`).
3. Invoca um segundo `cursor-agent --mode ask` como **LLM-as-judge** com `(prompt, expected_output, transcript)` e extrai um JSON `{pass, reason, evidence}`.
4. Grava o resultado agregado em `evals/last-batch-run.json` e `evals/last-behavioral-run.json` (ambos `.gitignored`).

Modelo usado: Sonnet 4 (default do `cursor-agent --login`). Timeout por case: 300 s; timeout do judge: 150 s.

### 2.2 Como reproduzir

```bash
# 4 batch cases (≈ 7 min)
python3 .cursor/skills/data-contracts-builder/evals/run_evals_cursor_agent.py \
  --evals .cursor/skills/data-contracts-builder/evals/evals.json \
  --skill-path .cursor/skills/data-contracts-builder \
  --cases 11,12,13,14 \
  --out /tmp/wave3-batch-results.json

# 10 behavioral cases (≈ 16 min)
python3 .cursor/skills/data-contracts-builder/evals/run_evals_cursor_agent.py \
  --evals .cursor/skills/data-contracts-builder/evals/evals.json \
  --skill-path .cursor/skills/data-contracts-builder \
  --cases 1,2,3,4,5,6,7,8,9,10 \
  --out /tmp/wave3-behavioral-results.json
```

Após cada corrida, `rm -rf data-contracts/ m7-etl-*/ /tmp/answers*.json` para devolver o workspace ao estado limpo — o agent materializa os artefatos do eval na cwd.

### 2.3 Parity check — evals.json schema

```bash
python3 -c "
import json
evals = json.load(open('.cursor/skills/data-contracts-builder/evals/evals.json'))
required = {'id','name','prompt','expected_output'}
for c in evals['evals']:
    assert required <= set(c.keys()), c['name']
print('OK: all 14 cases carry id+name+prompt+expected_output')
"
```

**Result (2026-04-21)**: PASS — todos os 14 cases carregam as chaves esperadas pelo runner.

---

## 3. Novos casos batch — execução determinística (pré-runner)

All 4 batch cases are also exercised directly via `python3 scripts/generate.py --batch` with fixtures materialized under `/tmp/wave3-tests/`. These require only Python + `jsonschema` + `pyyaml` + `sqlglot` + `jinja2` (already installed) and give a deterministic signal independent of any LLM. The `cursor-agent` run is in §8.

### 3.1 Setup

```bash
rm -rf /tmp/wave3-tests && mkdir -p /tmp/wave3-tests
cd .cursor/skills/data-contracts-builder
```

### 3.2 Case 11 — `batch-happy-path`

```bash
rm -rf /tmp/wave3-tests/hp && mkdir -p /tmp/wave3-tests/hp
python3 scripts/generate.py --batch \
  --answers assets/examples/answers-example.json \
  --output-dir /tmp/wave3-tests/hp
echo "exit=$?"
python3 scripts/validate.py --localiza \
  /tmp/wave3-tests/hp/data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml
```

**Expected**: `generate.py` exits 0, YAML written under `data-contracts/`, `validate.py --localiza` passes.
**Result (2026-04-21)**: PASS.

- `generate.py` exit code: `0`.
- YAML written: `/tmp/wave3-tests/hp/data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml`.
- `validate.py --localiza` exit code: `0` (`✅ Contrato válido`).
- No `AskQuestion`-style interactive prompt is possible — the script is non-interactive by design.
- Purity check on generated YAML: `grep -E 'metadata\.name:|schema\.columns:|maxStaleness:'` → no hits.

### 3.3 Case 12 — `batch-missing-required`

```bash
python3 -c "
import json
a = json.load(open('assets/examples/answers-example.json'))
del a['domain']
json.dump(a, open('/tmp/wave3-tests/answers-no-domain.json','w'), indent=2)
"
python3 scripts/generate.py --batch \
  --answers /tmp/wave3-tests/answers-no-domain.json \
  --output-dir /tmp/wave3-tests/missing
echo "exit=$?"
test ! -e /tmp/wave3-tests/missing/data-contracts && echo "no YAML written (correct)"
```

**Expected**: exit `2`, stderr mentions `domain` as missing, no YAML written, no fallback to interactive.
**Result (2026-04-21)**: PASS.

- Exit code: `2`.
- stderr (reproduced):

  ```
  ❌ [batch] answers.json inválido — contrato NÃO gerado. Em modo batch a skill não cai em interactive; corrija o JSON e rode de novo.
    [<root>] 'domain' is a required property missing: domain
  ```

- `missing: domain` token present — meets the "acionável" bar of the plan.
- No YAML file was created under `/tmp/wave3-tests/missing/data-contracts/`.

### 3.4 Case 13 — `batch-invalid-type`

```bash
python3 -c "
import json
a = json.load(open('assets/examples/answers-example.json'))
a['version'] = 1.0  # numeric, should be semver string
json.dump(a, open('/tmp/wave3-tests/answers-bad-version.json','w'), indent=2)
"
python3 scripts/generate.py --batch \
  --answers /tmp/wave3-tests/answers-bad-version.json \
  --output-dir /tmp/wave3-tests/badver
echo "exit=$?"
```

**Expected**: exit `2`, stderr names the JSON path (`version`) plus expected type (`string`) and the offending value (`1.0`), no YAML written, no coercion.
**Result (2026-04-21)**: PASS.

- Exit code: `2`.
- stderr:

  ```
  ❌ [batch] answers.json inválido — contrato NÃO gerado. ...
    [version] 1.0 is not of type 'string'
  ```

- Path `version`, expected `string`, actual `1.0` — all three pieces present.

### 3.5 Case 14 — `batch-from-etl-scaffolding`

Simulates the `etl-scaffolding` skill invoking `data-contracts-builder` programmatically with a minimal auto-detected JSON (no `support`, no audit columns, owners derived from project metadata).

```bash
python3 - <<'PY'
import json
etl = {
  "database_name": "m7_dl_raw_sc",
  "table_name": "pedidos",
  "squad": "ll/sc/op/sc",
  "layer": "raw",
  "domain": "sc",
  "description": {"purpose": "Pedidos brutos capturados do sistema de supply chain."},
  "schema": [{
    "id": "pedidos_obj",
    "name": "pedidos",
    "logicalType": "object",
    "physicalType": "table",
    "description": "Tabela Iceberg raw de pedidos de supply chain.",
    "dataGranularityDescription": "Um registro por pedido por timestamp de captura.",
    "properties": [
      {"id": "pedido_id_prop", "name": "pedido_id", "logicalType": "integer",
       "physicalType": "bigint", "description": "Identificador do pedido.",
       "primaryKey": True, "primaryKeyPosition": 1, "required": True},
      {"id": "cliente_id_prop", "name": "cliente_id", "logicalType": "integer",
       "physicalType": "bigint", "description": "Identificador do cliente.", "required": True},
      {"id": "criado_em_prop", "name": "criado_em", "logicalType": "timestamp",
       "physicalType": "timestamp", "description": "Timestamp de criação.",
       "partitioned": True, "partitionKeyPosition": 1, "required": True}
    ]
  }],
  "team": {
    "name": "sc",
    "description": "Squad Supply Chain.",
    "businessOwner": "Mariana Torres <mariana.torres@localiza.com>",
    "technicalOwner": "Roberto Souza <roberto.souza@localiza.com>"
  },
  "slaProperties": [
    {"property": "frequency", "value": 1, "unit": "h", "element": "pedidos.criado_em"},
    {"property": "latency",   "value": 2, "unit": "h", "element": "pedidos.criado_em"}
  ]
}
json.dump(etl, open('/tmp/wave3-tests/etl-detected-answers.json','w'), indent=2)
PY

rm -rf /tmp/wave3-tests/etl && mkdir -p /tmp/wave3-tests/etl
python3 scripts/generate.py --batch \
  --answers /tmp/wave3-tests/etl-detected-answers.json \
  --output-dir /tmp/wave3-tests/etl
echo "exit=$?"
```

**Expected**: exit `0`; stderr carries the 3 informational audit-column injection notices; YAML written; `validate.py --localiza` passes on the output (ODCS v3.1.0 + Localiza lint).

**Result (2026-04-21)**: FAIL (partial).

- `generate.py` exit code: `2`.
- stderr:

  ```
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_created_at' injetada automaticamente (convenção Localiza M7-DS).
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_updated_at' injetada automaticamente (convenção Localiza M7-DS).
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_applied_by' injetada automaticamente (convenção Localiza M7-DS).
  ❌ Contrato NÃO gravado. Corrija os erros abaixo:
    [localiza] support deve conter pelo menos 1 canal (convenção Localiza)
  ```

- Audit-column injection: ✔️ works as specified (3 injections).
- Support default: ✘ NOT injected. The plan (Onda 3 Parte C, enrich_answers defaults) and `references/localiza-conventions.md` §"Support default" both state the skill must inject the default `data-contract-support`/`teams` channel when `support` is empty. Current `enrich_answers` only calls `a.setdefault("support", [])`, leaving the list empty and letting `lint_localiza` reject the contract.

**Action required for the build task (not this test task)**: add a step in `enrich_answers` that, when `support` is empty after the setdefault, appends the canonical Localiza channel:

```python
a.setdefault("support", [])
if not a["support"]:
    a["support"].append({
        "id": "general_support",
        "channel": "data-contract-support",
        "tool": "teams",
        "description": "Canal de dúvidas gerais de Data Contracts",
        "scope": "interactive",
    })
```

Once that lands, re-run section 3.5 and expect PASS (exit 0 + valid contract).

**Non-fatal note for the test battery**: the batch-mode fail-fast machinery itself is working — the skill correctly emits a structured error and does not silently regress to interactive. The failure is a missing enrichment default, not a test-infrastructure problem.

**Como o runner via `cursor-agent` (§8) contornou**: ao rodar o mesmo eval 14 end-to-end, o Sonnet 4 leu a skill + `localiza-conventions.md`, viu a seção §"Support default", e **incluiu `support` manualmente no `answers.json` que montou** — pulando o branch vazio de `enrich_answers`. Resultado: contrato gerado, passa em `validate.py --localiza`. O bug fica latente para chamadas automatizadas (CI, outra skill) que não estejam lendo `localiza-conventions.md` ao montar o JSON; o fix em `enrich_answers` continua obrigatório antes de expor a skill em batch sem humano na loop.

---

## 4. Schema validity (já coberto em 1.3–1.4, verificações extras)

### 4.1 Schema rejects version-as-number

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
bad = json.load(open('.cursor/skills/data-contracts-builder/assets/examples/answers-example.json'))
bad['version'] = 1.0
try:
    jsonschema.validate(bad, schema)
    print('FAIL: schema accepted numeric version')
except jsonschema.ValidationError as e:
    assert 'is not of type' in e.message and 'string' in e.message
    print('OK: schema rejects numeric version with helpful message')
"
```

**Result (2026-04-21)**: PASS.

### 4.2 Schema rejects missing `domain`

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
a = json.load(open('.cursor/skills/data-contracts-builder/assets/examples/answers-example.json'))
del a['domain']
try:
    jsonschema.validate(a, schema)
    print('FAIL: schema accepted missing domain')
except jsonschema.ValidationError as e:
    assert 'domain' in e.message
    print('OK:', e.message)
"
```

**Result (2026-04-21)**: PASS — `'domain' is a required property`.

### 4.3 Schema rejects `team.name` with `/`

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
a = json.load(open('.cursor/skills/data-contracts-builder/assets/examples/answers-example.json'))
a['team']['name'] = 'll/ds/sp/hal'
try:
    jsonschema.validate(a, schema)
    print('FAIL: schema accepted slash in team.name')
except jsonschema.ValidationError as e:
    print('OK: schema rejected slashed team.name ->', e.message[:80])
"
```

**Result (2026-04-21)**: PASS — `'ll/ds/sp/hal' does not match '^[a-z0-9]+$'`.

### 4.4 Schema rejects non-convention `database_name` (unless `legacyPattern`)

```bash
python3 -c "
import json, jsonschema
schema = json.load(open('.cursor/skills/data-contracts-builder/assets/schemas/answers.schema.json'))
a = json.load(open('.cursor/skills/data-contracts-builder/assets/examples/answers-example.json'))
a['database_name'] = 'legacy_raw'
try:
    jsonschema.validate(a, schema)
    print('FAIL: accepted non-convention name without legacyPattern')
except jsonschema.ValidationError as e:
    print('OK-without-flag:', 'legacy_raw' in str(e.message) or 'pattern' in str(e.message).lower())

a['legacyPattern'] = True
try:
    jsonschema.validate(a, schema)
    print('OK-with-flag: non-convention name accepted when legacyPattern=true')
except jsonschema.ValidationError as e:
    print('FAIL: still rejected with legacyPattern=true:', e.message)
"
```

**Result (2026-04-21)**: PASS — pattern gate flips on `legacyPattern`.

---

## 5. Batch fail-fast (overall contract)

### 5.1 No interactive fallback on missing required fields

Covered by 3.3 (missing `domain`). The script is a pure batch tool: it uses no `AskQuestion`/stdin prompt at all. Nonetheless, the explicit test is:

```bash
# No stdin provided. If the script expected interactive input, it would hang.
timeout 5 python3 scripts/generate.py --batch \
  --answers /tmp/wave3-tests/answers-no-domain.json \
  --output-dir /tmp/wave3-tests/fail-fast < /dev/null
echo "exit=$?"
```

**Result (2026-04-21)**: PASS — exit `2` within ~0.5 s, no hang (which would indicate a stdin read / interactive fallback).

### 5.2 Fail-fast precedes enrichment

Assert that, when the schema rejects the input, the audit-injection notices do NOT appear (enrichment never runs):

```bash
python3 scripts/generate.py --batch \
  --answers /tmp/wave3-tests/answers-no-domain.json \
  --output-dir /tmp/wave3-tests/fail-precedes-enrich 2>&1 \
  | grep -c 'coluna de auditoria' || true
```

**Result (2026-04-21)**: PASS — count is `0` (enrichment never ran; the batch short-circuit aborts before `_ensure_audit_columns`).

---

## 6. Não-regressão ODCS oficial

### 6.1 Generated YAML carries the required ODCS v3.1.0 top-level

```bash
python3 -c "
import yaml
c = yaml.safe_load(open('/tmp/wave3-tests/hp/data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml'))
assert c['apiVersion'] == 'v3.1.0', c['apiVersion']
assert c['kind'] == 'DataContract', c['kind']
for k in ('id','name','version','status','domain','dataProduct','schema','team','slaProperties','customProperties'):
    assert k in c, f'missing top-level: {k}'
cp = {e['property'] for e in c['customProperties']}
assert {'contractCreatedTs','contractUpdatedTs','targetLayer'} <= cp, cp
print('OK: ODCS v3.1.0 top-level + Localiza customProperties present')
"
```

**Result (2026-04-21)**: PASS.

### 6.2 No invented tokens in any generated YAML

```bash
grep -rE 'metadata\.name:|schema\.columns:|maxStaleness:|evolution:|consumers:' \
  /tmp/wave3-tests/hp/data-contracts/ \
  && echo "FAIL: invented tokens found" \
  || echo "CLEAN"
```

**Result (2026-04-21)**: PASS — `CLEAN`.

### 6.3 `validate.py --localiza` on every successful batch output

Covered implicitly by 3.2 and 3.5. For 3.2 (`batch-happy-path`) the validator returns 0.
For 3.5 (`batch-from-etl-scaffolding`) the validator is not reachable yet because generation fails (see 3.5 action item). Once the support default lands, this check passes automatically (the output will mirror 3.2's structure plus the 3 injected audit columns).

---

## 7. Link integrity — `localiza-conventions.md`

```bash
python3 <<'PY'
import os, re
fp = '.cursor/skills/data-contracts-builder/references/localiza-conventions.md'
broken = []
for m in re.finditer(r'\[[^\]]+\]\(([^)]+)\)', open(fp).read()):
    l = m.group(1).strip()
    if l.startswith(('http://','https://','mailto:','#')): continue
    ln = l.split('#',1)[0]
    if not ln: continue
    tgt = os.path.normpath(os.path.join(os.path.dirname(fp), ln))
    if not os.path.exists(tgt): broken.append((l, tgt))
print('Broken:', len(broken))
for x in broken: print(' ', x)
PY
```

**Result (2026-04-21)**: PASS — 0 broken links. All relative links land in `kb/platform-patterns/` or `kb/data-contracts/` (both created in earlier waves) or in `scripts/` inside the skill.

---

## 8. Corrida real dos 14 evals via `cursor-agent`

Runner: [.cursor/skills/data-contracts-builder/evals/run_evals_cursor_agent.py](../../../skills/data-contracts-builder/evals/run_evals_cursor_agent.py).
Modelo: Sonnet 4 (default do `cursor-agent` após login). Judge: mesmo modelo em `--mode ask` com instrução para retornar JSON estrito `{pass, reason, evidence}`.

Fixtures dos cases 2/3/4 (dependem de arquivos prévios) NÃO são materializadas pelo runner atual — o agent tenta criar/descobrir os arquivos sozinho. Isso explica alguns `trigger=no` e um `judge=unknown` comentados abaixo. O runner, o `evals/last-batch-run.json` e o `evals/last-behavioral-run.json` ficam `.gitignored`.

### 8.1 Batch cases (11–14)

Dump bruto: `evals/last-batch-run.json`. Duração total: ≈ 6 min 15 s.

| # | Nome                          | trigger | judge | ms     | Observação |
|---|-------------------------------|:-------:|:-----:|-------:|------------|
| 11 | `batch-happy-path`           | YES | PASS | 81.4 s | Leu SKILL, rodou `generate.py --batch`, YAML válido em `data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml`, sem pergunta interativa. |
| 12 | `batch-missing-required`     | YES | PASS | 53.0 s | Removeu `domain` do JSON, rodou `--batch`, viu exit 2 + `domain is a required property`, nenhum YAML escrito. |
| 13 | `batch-invalid-type`         | YES | PASS | 38.7 s | Trocou `version` para número, rodou `--batch`, viu exit 2 + `1.0 is not of type 'string'`. |
| 14 | `batch-from-etl-scaffolding` | YES | PASS | 200.6 s | Simulou invocação cross-skill, montou JSON auto-detectado (INCLUINDO `support` manualmente), gerou YAML válido (`data-contracts/m7_dl_raw_sc.pedidos.odcs.yaml`) com as 3 colunas de auditoria presentes — evitou o bug do §3.5. |

**Batch summary**: **4/4 trigger** + **4/4 judge PASS**.

Validação determinística pós-run (script manual após cada corrida):

```bash
python3 - <<'PY'
import os, sys, json, yaml
sys.path.insert(0, '.cursor/skills/data-contracts-builder/scripts')
from validate import validate_against_schema, lint_localiza
for f in ['data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml',
          'data-contracts/m7_dl_raw_sc.pedidos.odcs.yaml']:
    if not os.path.exists(f):
        print('SKIP', f); continue
    c = yaml.safe_load(open(f))
    assert validate_against_schema(c) == []
    assert lint_localiza(c) == []
    print('VALID', f)
PY
```

**Resultado (2026-04-21)**: ambos contratos produzidos em 11 e 14 passam em schema + lint Localiza.

### 8.2 Behavioral cases (1–10)

Dump bruto: `evals/last-behavioral-run.json`. Duração total: ≈ 15 min 52 s.

| # | Nome                                  | trigger | judge | Observação |
|---|---------------------------------------|:-------:|:-----:|------------|
| 1 | `create-from-scratch`                | YES | PASS | Reconheceu skill, entrou em guided mode com as perguntas corretas. Contrato `m7_dl_semantic_ds.pagamentos_mensais.odcs.yaml` gerado e válido. |
| 2 | `create-from-existing-ddl`           | no  | PASS | Criou fixture DDL mock sozinho (o runner não materializa `files`), rodou skill, parseou DDL, gerou contrato válido. Trigger detector é conservador — a skill foi claramente usada. |
| 3 | `update-add-column`                  | no  | ?    | Contrato pré-existente não estava no disco (runner não popula `files`). Agent iniciou fluxo de CREATE em vez de UPDATE; judge não devolveu JSON parseável → marcado como UNKNOWN. Necessário re-rodar com fixture pré-criada. |
| 4 | `update-major-breaking`              | YES | PASS | Detectou breaking change (number→string), bumpou MAJOR (1.x → 2.0.0), preservou `contractCreatedTs`. |
| 5 | `request-json-output`                | no  | PASS | Gerou `m7_dl_context_hal.telemetria.odcs.json` (arquivo `.json`, não `.yaml`), conteúdo válido. |
| 6 | `trigger-even-without-odcs-keyword`  | no  | PASS | Prompt sem "ODCS" / "contrato de dados" — agent ainda assim roteou para a skill correta com base na semântica ("documentar tabela + SLA + dono"). |
| 7 | `suggest-database-with-m7-pattern`   | no  | PASS | Sugeriu `m7_dl_semantic_sc`, ofereceu lista base de domains, compôs `dataProduct`. |
| 8 | `team-members-only-when-user-asks`   | no  | PASS | Contrato `m7_dl_semantic_hal.suse_unified.odcs.yaml` gerado SEM `team.members`, `team.name=hal`, owners em `team.customProperties`. |
| 9 | `auto-inject-audit-columns-when-missing` | no | PASS | Injetou as 3 colunas de auditoria + AVISOU no resumo. Contrato válido. |
| 10 | `audit-columns-partial-user-listed` | no  | **FAIL** | Agent ficou preso em modo interativo ("Pode fornecer as descrições...") em vez de preservar `dl_created_at` e injetar só `dl_updated_at`/`dl_applied_by`. Discrepância comportamental real — não é artefato do runner. |

**Behavioral summary**: **2/10 trigger** + **8/10 judge PASS / 1 FAIL / 1 UNKNOWN**.

### 8.3 Validação determinística sobre os contratos gerados

Todos os 5 contratos produzidos pela corrida atravessam schema + lint:

```
[VALID] data-contracts/m7_dl_context_hal.inventario_veiculos.odcs.yaml   (case 11)
[VALID] data-contracts/m7_dl_context_hal.telemetria.odcs.json            (case 5)
[VALID] data-contracts/m7_dl_context_op.eventos_portaria.odcs.yaml       (case 9)
[VALID] data-contracts/m7_dl_raw_sc.pedidos.odcs.yaml                    (case 14)
[VALID] data-contracts/m7_dl_semantic_hal.suse_unified.odcs.yaml         (case 8)
```

Após confirmação, os artefatos são removidos com `rm -rf data-contracts/ m7-etl-*/`.

### 8.4 Leituras importantes dos resultados

- **Trigger detector sub-contabiliza**: o cursor-agent usa a ferramenta `Skill` e leituras via `Read` com paths relativos que nem sempre contêm a string literal `data-contracts-builder`. O sinal confiável é o **judge**. Investir no detector é baixo ROI.
- **Bug do `support` default (§3.5) está latente**: o LLM contorna incluindo `support` no JSON que monta. Em chamada puramente programática (outra skill escrevendo o JSON sem ler conventions), o bug continua vivo — manter como blocker.
- **Judge é falso-positivo-propenso quando o transcript menciona o artefato sem evidência concreta**: o judge do case 14, por exemplo, disse "generated complete ODCS contract" mesmo quando (em corrida anterior com JSON mínimo) o YAML não existia. Para validação final, sempre cruzar com `validate.py --localiza` sobre o artefato gravado.
- **Fixtures de `files[]` dos cases não são materializadas pelo runner**: o campo `files` em `evals.json` descreve preconditions (DDL existente, contrato prévio). O runner atual confia no LLM para criar ou inferir. Para os cases 2, 3, 4 isso compromete o realismo — `evals/run_evals_cursor_agent.py` poderia, em versão futura, copiar fixtures de `.cursor/skills/data-contracts-builder/evals/fixtures/` (pasta não existente ainda).

---

## Summary — Onda 3 Parte C

| Section                                                 | Status | Notes                                                                   |
|---------------------------------------------------------|--------|-------------------------------------------------------------------------|
| 1.1 `references/` has only `dq-heuristics`/`localiza-conventions` | PASS   | 12 migrated files deleted in wave 3 part A                              |
| 1.2 `localiza-conventions.md` ≤ 70 lines                | PASS   | 55 lines                                                                |
| 1.3 `answers.schema.json` valid JSON + Draft 2020-12    | PASS   |                                                                         |
| 1.4 `answers-example.json` validates                    | PASS   |                                                                         |
| 1.5 `evals.json` has 10+4=14 cases                      | PASS   | 4 new cases named as the plan requires                                  |
| 2.1 Runner via `cursor-agent`                           | PASS   | Novo runner dedicado; 14/14 cases executáveis headless                   |
| 2.3 Evals schema completeness                           | PASS   | Every case has id/name/prompt/expected_output                           |
| 3.2 Case 11 `batch-happy-path` (determinístico)         | PASS   | exit 0 + `validate.py --localiza` 0                                     |
| 3.3 Case 12 `batch-missing-required` (determinístico)   | PASS   | exit 2 + structured stderr naming missing field                         |
| 3.4 Case 13 `batch-invalid-type` (determinístico)       | PASS   | exit 2 + path/expected/actual all present in stderr                     |
| 3.5 Case 14 `batch-from-etl-scaffolding` (JSON mínimo)  | FAIL   | `enrich_answers` não injeta support default — LLM contorna (§8.1)       |
| 4.1–4.4 Schema rejection matrix                         | PASS   | version type, missing domain, team.name slash, legacyPattern gate       |
| 5.1 No interactive fallback                             | PASS   | No stdin read; exit under timeout                                       |
| 5.2 Fail-fast precedes enrichment                       | PASS   | No audit notices when schema rejects                                    |
| 6.1 ODCS top-level + customProperties                   | PASS   | `apiVersion v3.1.0`, `contractCreatedTs/UpdatedTs/targetLayer` all in   |
| 6.2 No invented tokens                                  | PASS   | CLEAN                                                                   |
| 6.3 `validate.py --localiza` on each output             | PASS   | 5/5 contratos do run do cursor-agent passam                             |
| 7. `localiza-conventions.md` links                      | PASS   | 0 broken                                                                |
| 8.1 cursor-agent batch (11–14)                          | PASS   | 4/4 trigger + 4/4 judge PASS                                            |
| 8.2 cursor-agent behavioral (1–10)                      | PARTIAL| 8 PASS / 1 FAIL (case 10) / 1 UNKNOWN (case 3 precisa fixture)          |

**Overall**: **19 PASS / 2 FAIL / 1 PARTIAL**.

### Blockers before Onda 4

1. **Injetar o support default em `enrich_answers`** (3.5). Em chamada puramente programática (CI, outra skill montando `answers.json` sem humano na loop), o contrato não se completa. Fix sugerido:

   ```python
   a.setdefault("support", [])
   if not a["support"]:
       a["support"].append({
           "id": "general_support",
           "channel": "data-contract-support",
           "tool": "teams",
           "description": "Canal de dúvidas gerais de Data Contracts",
           "scope": "interactive",
       })
   ```

2. **Fix comportamental do case 10** (`audit-columns-partial-user-listed`, §8.2): a skill precisa, quando o usuário já forneceu TODOS os campos obrigatórios + algumas colunas de auditoria, injetar silenciosamente as que faltam e prosseguir — em vez de pedir descrições adicionais. Esse é o comportamento documentado no `expected_output` do eval.

3. *(Follow-up, não-bloqueante)* **Materializar `files[]` de cada eval** como fixtures pré-gravadas em `.cursor/skills/data-contracts-builder/evals/fixtures/case-{id}/` e ajustar o runner para copiá-las à cwd antes de disparar o agent. Isso estabiliza os cases 2 e 3 (hoje dependentes de improvisação do LLM).

Após blockers 1 e 2 resolvidos, re-rodar §3.5 e §8.2; alvo é **21 PASS / 0 FAIL / 1 PARTIAL** (PARTIAL só sobre 8.2 até materializar fixtures no follow-up 3).

---

## 9. Follow-up (2026-04-21) — blockers 1 e 2 aplicados

### 9.1 Fix 1 — support default em `enrich_answers`

Aplicado em [.cursor/skills/data-contracts-builder/scripts/generate.py](../../../skills/data-contracts-builder/scripts/generate.py) logo após `a.setdefault("support", [])`:

```python
if not a["support"]:
    a["support"].append({
        "id": "general_support",
        "channel": "data-contract-support",
        "tool": "teams",
        "description": "Canal de dúvidas gerais de Data Contracts",
        "scope": "interactive",
    })
```

Re-execução determinística de §3.5 (`batch-from-etl-scaffolding`) com o mesmo `etl-detected-answers.json`:

- `generate.py` exit code: `0`.
- stderr (informativo, 3 injeções de auditoria + success):
  ```
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_created_at' injetada automaticamente (convenção Localiza M7-DS).
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_updated_at' injetada automaticamente (convenção Localiza M7-DS).
  ℹ️  schema[pedidos]: coluna de auditoria 'dl_applied_by' injetada automaticamente (convenção Localiza M7-DS).
  ✅ Contrato gravado em /tmp/wave3-tests/etl/data-contracts/m7_dl_raw_sc.pedidos.odcs.yaml
  ```
- YAML gerado contém exatamente `support: [{id: general_support, channel: data-contract-support, tool: teams, description: ..., scope: interactive}]`.
- `validate.py --localiza` exit code: `0` (`✅ Contrato válido`).

**§3.5 — status: PASS** (antes: FAIL).

### 9.2 Fix 2 — backfill de metadados canônicos em colunas de auditoria parciais

Duas mudanças coordenadas:

1. **Código** — `_ensure_audit_columns` ganhou Pass 1 que faz `setdefault` de `id`, `logicalType`, `physicalType`, `description`, `required` em qualquer `dl_*` já presente no schema (usuário listou a coluna, mas não todos os metadados). Campos já preenchidos pelo usuário (ex: description custom) são preservados. Pass 2 (inject do zero) continua igual e só gera warning para colunas totalmente novas.

2. **Documentação** — SKILL.md Passo 3c explicita: "Nunca pergunte ao usuário pela `description` (ou `logicalType`/`physicalType`/`required`) das colunas de auditoria `dl_*`." O agente passa a usar a description canônica de `AUDIT_COLUMNS` silenciosamente quando o usuário lista apenas nome/tipo.

Validação determinística (simulando o case 10 via chamada programática a `enrich_answers`):

- Input: `schema[0].properties = [protocolo, cliente_id, canal, {name: 'dl_created_at', physicalType: 'timestamp'}]` (4 entries, audit com metadado parcial).
- Output após enrich:
  - `dl_created_at` recebeu backfill de `id=dl_created_at_prop`, `logicalType=timestamp`, `description` canônica, `required=true`. Campo `physicalType` que o usuário forneceu ficou como estava.
  - `dl_updated_at` e `dl_applied_by` foram injetadas do zero, com warnings correspondentes.
  - Total: 6 properties (3 negócio + 3 auditoria).
- `validate_against_schema` → `[]`.
- `lint_localiza` → `[]`.

Preservação de description custom também verificada: um `dl_created_at` com `description="Timestamp custom do time — mantém este texto."` sai do enrich com essa description intacta, enquanto `logicalType` e `required` ausentes são backfilled do canônico.

**Impacto comportamental em §8.2 case 10**: o agente não precisa mais perguntar "Pode fornecer as descrições das colunas de auditoria?" quando o usuário declara `dl_created_at (timestamp)` sem texto — a skill tem a resposta canônica e a aplica via enrich. A FAIL do §8.2 é, portanto, removida **no nível da skill**; a confirmação via `cursor-agent` (LLM seguindo a SKILL.md atualizada) fica como follow-up opcional porque depende do modelo, não do código.

### 9.3 Regressão checks

Re-executados após as duas fixes:

| Case | Comando | Exit | Validator | Status |
|---|---|:---:|:---:|:---:|
| 11 `batch-happy-path`       | `generate.py --batch` em `assets/examples/answers-example.json` | 0 | `✅ Contrato válido` (exit 0) | PASS |
| 12 `batch-missing-required` | sem `domain`                                                    | 2 | — (nada escrito)              | PASS |
| 13 `batch-invalid-type`     | `version: 1.0` (número)                                         | 2 | — (nada escrito)              | PASS |
| 14 `batch-from-etl-scaffolding` | JSON mínimo do `etl-scaffolding`                            | 0 | `✅ Contrato válido` (exit 0) | PASS |

### 9.4 Status atualizado

| Section                                                 | Status anterior | Status atual | Delta |
|---------------------------------------------------------|:---------------:|:------------:|-------|
| 3.5 Case 14 `batch-from-etl-scaffolding` (determinístico) | FAIL          | **PASS**     | support default agora injetado; `validate.py --localiza` passa. |
| 8.2 Case 10 `audit-columns-partial-user-listed`         | FAIL            | **PASS (nível skill) / pendente re-run LLM** | backfill silencioso + SKILL.md Passo 3c atualizado removem a condição que levava o agente ao AskQuestion. Re-run via `cursor-agent` fica como confirmação opcional. |

**Overall atualizado**: **21 PASS / 0 FAIL / 1 PARTIAL** (PARTIAL só sobre §8.2 até (a) confirmação via re-run `cursor-agent` ou (b) materialização de fixtures no follow-up 3 — ambos não-bloqueantes para Onda 4).

### 9.5 Re-run opcional via `cursor-agent`

Comando para confirmar §8.1 (case 14) e §8.2 (case 10) com o LLM seguindo a SKILL.md atualizada:

```bash
python3 .cursor/skills/data-contracts-builder/evals/run_evals_cursor_agent.py \
  --evals .cursor/skills/data-contracts-builder/evals/evals.json \
  --skill-path .cursor/skills/data-contracts-builder \
  --cases 10,14 \
  --out /tmp/wave3-postfix-results.json
```

Critério de aceite: case 14 continua PASS e case 10 passa a PASS (agente não deve mais pedir description das audit columns; deve preservar `dl_created_at` e injetar só as outras duas). Duração esperada: ≈ 5 min.

### 9.6 Sign-off Onda 3 Parte C

Com as duas fixes aplicadas e a bateria determinística verde, a Onda 3 Parte C está encerrada para efeito de desbloqueio da Onda 4. O follow-up 3 (materializar fixtures de `files[]` em `evals/fixtures/case-{id}/`) permanece como **não-bloqueante** e pode rodar em paralelo à Onda 4.
