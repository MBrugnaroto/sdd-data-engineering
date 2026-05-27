# Wave 2 — Skill tests (ETL Scaffolding refactor)

Bateria de testes manuais + automatizáveis para validar a Onda 2 da refactor ETL Scaffolding. Execute-os antes de commitar e depois de qualquer mudança estrutural na skill.

> Rode a partir da raiz do repositório. Substitua `$PY` por `python3.12` ou pelo seu binário 3.12+.
> Se `rg` (ripgrep) não estiver disponível, troque por `grep -rEn` nos blocos da §3 e §11 (mesmo efeito; regex estendido).

## 1. Estrutura da skill (sanity)

```bash
ls .cursor/skills/etl-scaffolding/references/
# esperado: common-conventions.md, decision-tree.md, emr-spark.md, glue-etl.md, glue-python-shell.md, lambda.md
# NÃO deve conter: runtime-matrix.md
```

```bash
ls .cursor/skills/etl-scaffolding/scripts/
# esperado: generate.py, render.py, validators.py, odcs_loader.py
```

- **PASS** se `runtime-matrix.md` foi removido da skill.
- **PASS** se `odcs_loader.py` existe sob `scripts/`.

## 2. Linhas por reference (thin-bridge ≤ 50)

```bash
wc -l .cursor/skills/etl-scaffolding/references/{glue-etl,emr-spark,glue-python-shell,lambda}.md
```

- **PASS** se cada arquivo tem ≤ 50 linhas.
- **PASS** se todos citam explicitamente pelo menos 1 link para `kb/aws/` ou `kb/platform-patterns/`.

## 3. Grep negativo — conteúdo que migrou para KB não deve mais aparecer na skill

Os patterns abaixo miram **conteúdo canônico** (implementações, exemplos longos), **não** menções legítimas a anti-patterns (ex: `"nunca getResolvedOptions"`).

```bash
# Stack EMR detalhada — bloco de código com SparkSession.builder (migrou para kb/aws/emr/)
! rg -n "^\s*spark\s*=\s*SparkSession\.builder" .cursor/skills/etl-scaffolding/references/
! rg -n "release 7\.x" .cursor/skills/etl-scaffolding/references/

# LambdaConfig completo / event shape — blocos de definição (migrou para kb/aws/lambda/)
! rg -n "^\s*@dataclass" .cursor/skills/etl-scaffolding/references/lambda.md
! rg -n "class LambdaConfig" .cursor/skills/etl-scaffolding/references/lambda.md
! rg -n "def from_event\s*\(" .cursor/skills/etl-scaffolding/references/lambda.md

# Stack detalhada EMR/Glue init — blocos de código (migrou para kb/aws/)
! rg -n "^from awsglue\.job" .cursor/skills/etl-scaffolding/references/
! rg -n "Job\.init\s*\(" .cursor/skills/etl-scaffolding/references/

# Event shape canônico detalhado em common-conventions (migrou)
! rg -n '"start_date":\s*"2026' .cursor/skills/etl-scaffolding/references/common-conventions.md
! rg -n '"evolve_schema":\s*(true|false)' .cursor/skills/etl-scaffolding/references/common-conventions.md

# getResolvedOptions como uso real (import ou chamada) — anti-pattern nunca deve executar
! rg -n "from awsglue\.utils import getResolvedOptions" .cursor/skills/etl-scaffolding/
! rg -n "getResolvedOptions\s*\(" .cursor/skills/etl-scaffolding/
```

- **PASS** se todos os `!` retornam exit 0 (nenhum match).
- **Nota:** menções textuais a `getResolvedOptions`, `LambdaConfig`, `awsglue.job.Job` como **anti-patterns** ou descrição do que a skill gera (ex: "`LambdaConfig` com `from_event(event)`") são **permitidas**; os patterns acima só capturam **blocos de código / implementações**.

## 4. kb_domains no frontmatter do SKILL.md

```bash
rg -n "^kb_domains:" .cursor/skills/etl-scaffolding/SKILL.md
rg -n "^\s+- (aws|medallion|platform-patterns|data-contracts)\s*$" .cursor/skills/etl-scaffolding/SKILL.md
```

- **PASS** se `kb_domains` declara: `aws`, `medallion`, `platform-patterns`, `data-contracts`.

## 5. Passo 2.5 + seção Modo batch presentes no SKILL.md

```bash
rg -n "Passo 2.5" .cursor/skills/etl-scaffolding/SKILL.md
rg -n "Modo batch" .cursor/skills/etl-scaffolding/SKILL.md
```

- **PASS** se ambas as seções existem.

## 6. `odcs_loader.py` — smoke contra fixture ODCS

```bash
$PY .cursor/skills/etl-scaffolding/scripts/odcs_loader.py \
    .cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml
```

Esperado extrair:

- `database : m7_dl_context_hal`
- `table    : inventario_veiculos`
- `layer    : context`
- `squad    : hal`
- `pk       : vehicle_id`

## 7. Modo batch `--answers` — smoke dos 4 runtimes

```bash
TMP=$(mktemp -d); cd $TMP

# Glue ETL
cat > answers-glue-etl.json <<'EOF'
{"runtime": "glue-etl", "project_name": "smoke-glue-etl", "project_description": "x",
 "author_name": "t", "author_email": "t@localiza.com", "squad": "ll/ds/sp/hal",
 "env_default": "dev", "layer": "context", "database_name": "db", "table_name": "tbl",
 "include_schema_evolution": true, "include_table_maintenance": true}
EOF

$PY <REPO>/.cursor/skills/etl-scaffolding/scripts/generate.py \
    --answers answers-glue-etl.json --output-dir . ; echo "exit=$?"
```

Repita para `emr-spark` (mesmos campos), `glue-python-shell` (adicionar `"engine": "polars"`), `lambda` (adicionar `"engine": "polars"`, `"destination": "iceberg"`).

- **PASS** se cada chamada retorna exit 0 e gera pasta `smoke-<runtime>/` com `pyproject.toml` + `pipeline/` + `src/`.

## 8. Modo batch — exit codes de falha

```bash
# Campos faltando -> exit 2
echo '{"runtime": "glue-etl"}' > bad.json
$PY <REPO>/.cursor/skills/etl-scaffolding/scripts/generate.py \
    --answers bad.json --output-dir .
test $? -eq 2 && echo "PASS: validation => exit 2"

# Arquivo inexistente -> exit 3
$PY <REPO>/.cursor/skills/etl-scaffolding/scripts/generate.py \
    --answers nonexistent.json --output-dir .
test $? -eq 3 && echo "PASS: missing file => exit 3"

# Mutex --config + --answers -> argparse exit != 0
$PY <REPO>/.cursor/skills/etl-scaffolding/scripts/generate.py \
    --answers x --config y --output-dir . 2>&1 | grep -q "not allowed with" \
    && echo "PASS: mutex enforced"
```

## 9. Compatibilidade retroativa `--config`

```bash
$PY <REPO>/.cursor/skills/etl-scaffolding/scripts/generate.py \
    --config answers-glue-etl.json --output-dir .
```

- **PASS** se ainda gera projeto (alias aceito).

## 10. ODCS prefill — `contract_to_answers()` produz dict parcial

```bash
$PY -c "
import sys
sys.path.insert(0, '<REPO>/.cursor/skills/etl-scaffolding/scripts')
from pathlib import Path
from odcs_loader import load_contract, contract_to_answers
c = load_contract(Path('<REPO>/.cursor/skills/data-contracts-builder/assets/examples/full-example.odcs.yaml'))
a = contract_to_answers(c)
assert a['database_name'] == 'm7_dl_context_hal', a
assert a['table_name'] == 'inventario_veiculos', a
assert a['layer'] == 'context', a
assert a['squad'] == 'hal', a
# Campos não prefill-áveis não aparecem
assert 'runtime' not in a
assert 'engine' not in a
assert 'project_name' not in a
print('PASS')
"
```

## 11. Não-regressão da Onda 1

```bash
# KB continua sem bucket pattern obsoleto
! rg -n "\-zone-\{env\}|\-zone\{suffix\}" .cursor/kb/aws/

# KB continua sem getResolvedOptions
! rg -n "getResolvedOptions" .cursor/kb/aws/

# Sub-domínio EMR ainda existe
test -d .cursor/kb/aws/emr/ && echo "PASS: kb/aws/emr/ preserved"
test -f .cursor/kb/aws/runtime-matrix.md && echo "PASS: kb/aws/runtime-matrix.md preserved"
test -f .cursor/kb/aws/lambda/patterns/data-job.md && echo "PASS: data-job.md preserved"
```

## 12. Checklist de commit

Antes de commitar a Onda 2:

- [ ] Seções 1-11 todas **PASS**.
- [ ] `git diff --stat .cursor/skills/etl-scaffolding/` mostra ~9 arquivos tocados (4 references encolhidos, 1 deletado, 1 common podado, SKILL.md, generate.py, novo odcs_loader.py).
- [ ] Nenhum arquivo de KB foi alterado nesta onda (isolation entre ondas).
- [ ] `build-plugin.sh` (se executado) copia `odcs_loader.py` junto com `generate.py` — fazer dry-run antes de shippar o plugin.

## Rollback

`git revert <SHA-onda2>` restaura references gordos + remove `odcs_loader.py` + remove suporte a `--answers`. Onda 1 permanece intacta (nenhuma dependência cruzada).
