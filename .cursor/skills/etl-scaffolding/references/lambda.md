# Runtime: AWS Lambda (zip) — checklist de geração

Conhecimento canônico (runtime, `LambdaConfig`, event shape, limites, Polars/Athena, Iceberg vs S3 Parquet) vive em [`../../../kb/aws/lambda/patterns/data-job.md`](../../../kb/aws/lambda/patterns/data-job.md) e [`../../../kb/aws/lambda/concepts/lambda-event-shape.md`](../../../kb/aws/lambda/concepts/lambda-event-shape.md). Esta página lista **o que a skill `etl-scaffolding` efetivamente gera** quando `runtime=lambda`.

## Checklist da geração

A skill pergunta `engine` (`polars` | `athena`) e `destination` (`s3-parquet` | `iceberg`) antes de gerar. Arquivos gerados mudam de acordo.

### Sempre gera

- `pipeline/{job_name}.py` — entry point `lambda_handler(event, context)` (**não** `main()`; regra crítica #4).
- `src/{job_name}_lib/config.py` — `LambdaConfig` com `from_event(event)` combinando env vars + payload. **Sem** `args.py` (Lambda não usa argparse; regra crítica #4).
- `src/{job_name}_lib/utils/{logging,exceptions}.py` — thin wrappers canônicos ([logging-and-exceptions](../../../kb/platform-patterns/patterns/logging-and-exceptions.md)).
- `build.sh` — gera **`.zip`** (não wheel; Lambda não aceita wheels soltos).
- `buildspec.yml` — sobe zip para `s3://m7-ds-lambda-artifacts{env}/{squad}/{project_name}/{project_name}.zip`.
- `tests/conftest.py` — fixtures boto3/moto + `sample_event` fixture.
- `pyproject.toml`, `setup.cfg`, `.githooks/pre-push`, `.gitignore`, `README.md`.
- Sem `context.py` (regra crítica #3: Lambda não tem Spark).

### Depende de `engine`

- `engine=polars` → `src/{job_name}_lib/etl/{extract,transform,load}.py` (E/T/L; só `Extract` tem boilerplate — regra crítica #8).
- `engine=athena` → `src/{job_name}_lib/etl/handler.py` (função `run(config, event)`; single-file).

### Depende de `destination`

- `destination=iceberg` (+ `include_schema_evolution=true`) → `migrations/0001-create-table.sql` + `src/{job_name}_lib/utils/schema_evolution_runner.py`. Regra crítica #7.
- `destination=s3-parquet` → **não** gera `migrations/`, **não** gera `schema_evolution_runner.py`. `LambdaConfig` usa `s3_output_prefix` (sem `output_bucket` Iceberg).

## Table maintenance

**Nunca** gerado em Lambda (regra crítica #6: só em `glue-etl`/`emr-spark`).

## O que a skill NÃO gera (regra crítica #10)

Função Lambda (recurso AWS), IAM role, permissões de invocação, triggers (S3 event, SQS, EventBridge), SAM/CDK templates. Apenas o pacote zip para ser referenciado pela infra.

## Aprofundar

- `LambdaConfig`, Polars/Athena, Iceberg/S3 Parquet, limites (15min, 250MB, cold start): [kb/aws/lambda/patterns/data-job.md](../../../kb/aws/lambda/patterns/data-job.md)
- Event shape canônico (`start_date`, `end_date`, `env`, `evolve_schema`): [kb/aws/lambda/concepts/lambda-event-shape.md](../../../kb/aws/lambda/concepts/lambda-event-shape.md)
