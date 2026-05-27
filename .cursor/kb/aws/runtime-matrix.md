# Runtime Matrix — Glue ETL vs EMR Spark vs Glue Python Shell vs Lambda

> **Purpose**: Side-by-side comparison of the four AWS runtimes Localiza uses for data jobs. Single source of truth for "what does runtime X provide, and what does it not provide?"
> **Confidence**: 0.90
> **MCP Validated**: 2026-04-22
> **Consumers**: `pipeline-architect` (runtime selection), `aws-data-architect` (platform trade-offs), [`etl-scaffolding` skill](../../skills/etl-scaffolding/SKILL.md) (project generation), reviewers.

## When to Use This Matrix

- Deciding **which runtime** to pick for a new ingestion/transformation job.
- Reviewing a PR that proposes a runtime change.
- Explaining to a new teammate what each stack includes.
- Debugging runtime-specific failures ("works on Glue, fails on EMR" → look up the `awsglue` row).

If you only need the template/scaffold for a chosen runtime, go directly to the [`etl-scaffolding` skill](../../skills/etl-scaffolding/SKILL.md).

---

## Stack básica

| Aspecto | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| Versão / runtime | AWS Glue 5.0 | EMR Serverless (release 7.x) | Glue Python Shell 3.9 | AWS Lambda (Python 3.12) |
| Python | 3.11 | 3.11+ (gerenciado) | 3.9 | 3.12 |
| Engine de processamento | Spark 3.5 | Spark 3.5 | Polars **ou** Athena | Polars **ou** Athena |
| Empacotamento | wheel (.whl) + script .py | wheel (.whl) + script .py | wheel (.whl) + script .py | zip (single artifact) |

## Bootstrap / contexto

| Arquivo/conceito | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| `context.py` como context manager | ✅ | ✅ | ❌ não existe | ❌ não existe |
| `atlas.aws.glue.init_glue_spark_contexts` | ✅ | ❌ | ❌ | ❌ |
| `GlueContext` + `awsglue.job.Job` | ✅ | ❌ | ❌ | ❌ |
| `SparkSession.builder` com Iceberg + Glue Catalog | ❌ (vem do `init_glue_spark_contexts`) | ✅ | ❌ | ❌ |
| `Job.init(applied_by, {})` / `Job.commit()` | ✅ | ❌ | ❌ | ❌ |
| `spark.stop()` no `__exit__` | ✅ | ✅ | ❌ | ❌ |

## Configuração e argumentos

| Aspecto | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| `args.py` | ✅ `argparse` + `parse_known_args` | ✅ idem | ✅ idem | ❌ não usa argparse (usa `event` + env vars) |
| `config.py` | ✅ `ETLConfig` (dataclass) | ✅ idem | ✅ idem (sem `output_bucket` para Iceberg se não aplicável) | ✅ `LambdaConfig` — combina env vars + event payload |
| Args universais: `--env`, `--start-date`, `--end-date`, `--evolve-schema` | ✅ | ✅ | ✅ | Traduzidos para campos do `event` / env vars |

## Entry point

| Runtime | Path | Função |
|---|---|---|
| `glue-etl` | `pipeline/{job_name}.py` | `main()` |
| `emr-spark` | `pipeline/{job_name}.py` | `main()` |
| `glue-python-shell` | `pipeline/{job_name}.py` | `main()` (ou `handler.py::run()` se `engine=athena`) |
| `lambda` | `pipeline/{job_name}.py` | `lambda_handler(event, context)` |

## Estrutura ETL

| Cenário | Arquivos |
|---|---|
| `glue-etl` / `emr-spark` | `etl/extract.py` + `etl/transform.py` + `etl/load.py` |
| `glue-python-shell` + `engine=polars` | `etl/extract.py` + `etl/transform.py` + `etl/load.py` |
| `glue-python-shell` + `engine=athena` | `etl/handler.py` apenas |
| `lambda` + `engine=polars` | `etl/extract.py` + `etl/transform.py` + `etl/load.py` |
| `lambda` + `engine=athena` | `etl/handler.py` apenas |

**Política de classes** (aplicada a todos os runtimes com E/T/L):

- `Extract`: gerar com `__post_init__` (monta `daily_partition_clause`) e `_run_query` (helper de query SQL/Polars). Método `get_data()` entra como TODO vazio.
- `Transform`: gerar **apenas a assinatura** (`@dataclass class Transform: spark: SparkSession, config: ETLConfig` ou equivalente para Polars) — o usuário escreve os métodos.
- `Load`: gerar **apenas a assinatura**. Sem `insert_current`/`insert_history`/`upsert` pré-prontos.

Rationale: métodos específicos vazam decisões de negócio (estratégia de escrita, history, upsert) que devem ser explícitas no momento de escrever o código, não herdadas silenciosamente.

## Dependências `atlas` (biblioteca interna Localiza)

| Módulo `atlas` | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| `atlas.aws.glue.init_glue_spark_contexts` | ✅ | ❌ | ❌ | ❌ |
| `atlas.schema_evolution.SchemaEvolution` | ✅ | ✅ | ✅ | ✅ |
| `atlas.spark.iceberg` (maintenance) | ✅ | ✅ | ❌ | ❌ |
| `atlas.utils.basic_functions.date_range` | ✅ | ✅ | ✅ | ✅ |
| `atlas.spark.stage_metrics.with_stage_metrics` | ✅ | ✅ | ❌ | ❌ |

## Storage / destinos suportados

| Destino | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| Iceberg via `DataLakeCatalog` | ✅ (padrão) | ✅ (padrão) | ✅ (via Athena ou Polars→S3 catalog) | ✅ (opcional — `destination=iceberg`) |
| S3 Parquet direto | — | — | ✅ | ✅ (padrão quando `destination=s3-parquet`) |

## Build, testes, CI/CD

| Aspecto | `glue-etl` | `emr-spark` | `glue-python-shell` | `lambda` |
|---|---|---|---|---|
| `build.sh` | ✅ wheel + migrations.zip | ✅ wheel + migrations.zip | ✅ wheel + migrations.zip | ✅ zip do pacote completo |
| `buildspec.yml` | ✅ upload pra S3 pattern padrão | ✅ upload pra S3 (`m7-ds-emr-scripts{ENV}`) | ✅ upload pra S3 | ✅ upload do zip pra S3 (sem `aws lambda update-function-code` — infra separada) |
| `pyproject.toml` | ✅ pytest + coverage 80% | ✅ idem | ✅ idem | ✅ idem |
| `setup.cfg` | ✅ | ✅ | ✅ | ✅ |
| `.githooks/pre-push` | ✅ | ✅ | ✅ | ✅ |
| Fixtures Spark (pytest) | ✅ | ✅ | ❌ | ❌ |
| Fixtures `boto3`/`moto` | ❌ | ❌ | ✅ | ✅ |

## Migrations e schema evolution

- **Aplicável quando** o destino é Iceberg.
- `glue-etl`: sempre aplicável. Gerar `migrations/0001-create-table.sql` + `schema_evolution_runner.py` se `include_schema_evolution=true`.
- `emr-spark`: idem (com `applied_from="EMR Serverless Spark Job"`).
- `glue-python-shell`: gerar apenas se o pipeline grava em Iceberg (quase sempre, exceto pipelines API→S3 bruto).
- `lambda`: gerar apenas se `destination=iceberg`.

## Table maintenance (Iceberg compaction/expire/orphan)

Só faz sentido em **runtimes Spark com Iceberg**:

- `glue-etl`: default `true`.
- `emr-spark`: default `true`.
- `glue-python-shell`: sempre `false` (não tem Spark).
- `lambda`: sempre `false`.

## Bucket pattern S3

Todos os runtimes seguem o mesmo pattern canônico de output bucket quando escrevem no Data Lake:

```text
{scheme}://m7-us-east-1-{layer}{env_suffix}/{squad}/...
```

onde:

- `{layer}` ∈ `{raw, context, semantic}` (medallion aliases `bronze`/`silver`/`gold` são normalizados antes).
- `env_suffix = "-hml"` se `env != "prod"`, senão vazio (sem `-prod`, `-dev`, `-uat`).
- `{scheme} = "s3a"` para `glue-etl` e `emr-spark` (Spark+Iceberg); `{scheme} = "s3"` para `glue-python-shell` e `lambda` (sem Hadoop FS).

Fonte canônica (inclui exemplos, erros comuns e regras de scheme): [bucket-and-path-conventions](../platform-patterns/patterns/bucket-and-path-conventions.md).

## Diferenças críticas de `context.py` entre `glue-etl` e `emr-spark`

### `glue-etl` — usa GlueContext + Job

```python
from awsglue.job import Job
from atlas.aws.glue import init_glue_spark_contexts

class ETLContext:
    def __post_init__(self):
        spark_configs = [...Iceberg + Glue Catalog + S3FileIO...]
        self.glue_context, self.spark = init_glue_spark_contexts(spark_configs=spark_configs)
        self.job = Job(self.glue_context)

    def __enter__(self):
        self.job.init(self.config.applied_by, {})
        return self

    def __exit__(self, ...):
        if exc_type is None:
            self.job.commit()
        self.spark.stop()
```

### `emr-spark` — SparkSession puro

```python
from pyspark.sql import SparkSession

class ETLContext:
    def __post_init__(self):
        self.spark = (
            SparkSession.builder
                .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
                .config("spark.sql.catalog.DataLakeCatalog", "org.apache.iceberg.spark.SparkCatalog")
                .config("spark.sql.catalog.DataLakeCatalog.warehouse", self.config.output_bucket)
                .config("spark.sql.catalog.DataLakeCatalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog")
                .config("spark.sql.catalog.DataLakeCatalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
                .config("spark.sql.catalog.DataLakeCatalog.http-client.apache.max-connections", "3000")
                .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
                .config("spark.sql.iceberg.vectorization.enabled", "true")
                .config("spark.sql.parquet.enableVectorizedReader", "true")
                .getOrCreate()
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.spark.stop()
        return False
```

**Observações importantes para EMR:**

- Não existe `Job.init/commit` → o pipeline não precisa "commitar" nada ao final.
- `warehouse` aponta para o bucket S3 configurado — EMR Serverless usa o mesmo pattern.
- Nenhum import de `awsglue` é feito (essa dependência não está disponível fora do Glue).

## Related

- [aws/glue/](./glue/index.md) — concepts e patterns do runtime Glue ETL
- [aws/emr/](./emr/index.md) — concepts e patterns do runtime EMR Serverless
- [aws/lambda/patterns/data-job.md](./lambda/patterns/data-job.md) — Lambda como data job (Polars/Athena + Iceberg opcional)
- [aws/glue/concepts/python-shell.md](./glue/concepts/python-shell.md) — runtime Glue Python Shell
- [platform-patterns/bucket-and-path-conventions](../platform-patterns/patterns/bucket-and-path-conventions.md) — fonte canônica de buckets/paths
- [`etl-scaffolding` skill](../../skills/etl-scaffolding/SKILL.md) — gera projetos completos para qualquer um dos quatro runtimes
