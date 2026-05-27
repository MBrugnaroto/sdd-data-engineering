# Runtime: AWS Glue Python Shell 3.9 — checklist de geração

Conhecimento canônico (runtime, `argparse` pattern, limites, Polars vs Athena) vive em [`../../../kb/aws/glue/concepts/python-shell.md`](../../../kb/aws/glue/concepts/python-shell.md). Esta página lista **o que a skill `etl-scaffolding` efetivamente gera** quando `runtime=glue-python-shell`.

## Checklist da geração

A skill pede `engine` antes de gerar. A estrutura muda entre `polars` e `athena`.

### Variante `engine=polars`

- `pipeline/{job_name}.py` — `main()` com args + config + E/T/L (3 arquivos).
- `src/{job_name}_lib/args.py` — `argparse + parse_known_args` (regra crítica #9; **nunca** `getResolvedOptions`).
- `src/{job_name}_lib/config.py` — `ETLConfig` com `output_bucket` Iceberg derivado via padrão canônico ([bucket-and-path-conventions](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md)); **sem** `primary_key` (não há merge Iceberg sem Spark).
- `src/{job_name}_lib/etl/extract.py` — classe `Extract` com `__post_init__` + `_run_query` (Polars helper).
- `src/{job_name}_lib/etl/{transform,load}.py` — só assinatura (regra crítica #8).
- Sem `context.py` (regra crítica #3: Python Shell não tem Spark).

### Variante `engine=athena`

- `pipeline/{job_name}.py` — `main()` chama `run(config)` do handler.
- `src/{job_name}_lib/etl/handler.py` — função `run(config)` com stub de Athena SQL (single-file; sem E/T/L split).
- Demais arquivos iguais à variante Polars.

### Comum a ambas as variantes

- `src/{job_name}_lib/utils/{logging,exceptions}.py` — thin wrappers canônicos ([logging-and-exceptions](../../../kb/platform-patterns/patterns/logging-and-exceptions.md)).
- `migrations/0001-create-table.sql` + `schema_evolution_runner.py` — se `include_schema_evolution=true`. `atlas.schema_evolution` é usado (via boto3, sem Spark).
- `tests/conftest.py` — fixtures boto3/moto (não há fixtures Spark — regra crítica #3).
- `buildspec.yml`, `build.sh` (gera wheel), `pyproject.toml`, `setup.cfg`, `.githooks/pre-push`, `.gitignore`, `README.md`.

## O que a skill NÃO gera (regra crítica #10)

Glue Job resource, IAM, triggers EventBridge/cron, `--additional-python-modules` config do job. Isso vem do time de infra.

## Aprofundar

- Runtime Python 3.9 + limites (~10GB RAM, 1 DPU = 16GB, sem paralelismo): [kb/aws/glue/concepts/python-shell.md](../../../kb/aws/glue/concepts/python-shell.md)
- `argparse + parse_known_args` (anti-pattern `getResolvedOptions`): [kb/aws/glue/concepts/python-shell.md](../../../kb/aws/glue/concepts/python-shell.md)
