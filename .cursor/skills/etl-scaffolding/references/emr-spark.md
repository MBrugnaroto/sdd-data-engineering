# Runtime: EMR Serverless Spark — checklist de geração

Conhecimento canônico (runtime, `SparkSession.builder`, diffs vs Glue, deploy) vive em [`../../../kb/aws/emr/`](../../../kb/aws/emr/index.md). Esta página lista **o que a skill `etl-scaffolding` efetivamente gera** quando `runtime=emr-spark`.

## Checklist da geração

Estrutura idêntica a `glue-etl`, **exceto** nos pontos abaixo. Ver [glue-etl.md](./glue-etl.md) para a árvore completa.

- `pipeline/{job_name}.py` — entry point com `main()` + `job()` + opcional `table_maintenance()`. **Não** chama `Job.init/commit` (não existe em EMR).
- `src/{job_name}_lib/args.py` — mesmo `argparse + parse_known_args` (regra crítica #9).
- `src/{job_name}_lib/config.py` — `ETLConfig` com `output_bucket` Iceberg; padrão canônico em [bucket-and-path-conventions](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md).
- `src/{job_name}_lib/context.py` — **`SparkSession.builder` puro** com configs Iceberg + Glue Catalog; **sem** `GlueContext`, **sem** `awsglue.job.Job`, **sem** `atlas.aws.glue.init_glue_spark_contexts`. Regras críticas #2 e #5. Template canônico em [kb/aws/emr/concepts/spark-session-emr.md](../../../kb/aws/emr/concepts/spark-session-emr.md).
- `src/{job_name}_lib/etl/{extract,transform,load}.py` — idênticos a `glue-etl` (regra crítica #8).
- `migrations/0001-create-table.sql` + `schema_evolution_runner.py` — se `include_schema_evolution=true`; o runner é gerado com `applied_from="EMR Serverless Spark Job"` (diff vs Glue).
- `atlas.spark.iceberg` (table maintenance) — se `include_table_maintenance=true` (regra crítica #6).
- `buildspec.yml` — artefatos vão para `s3://m7-ds-emr-scripts{env}/...`. Submissão da Application EMR Serverless (EntryPoint, `sparkSubmitParameters`) é **fora** do escopo da skill.

## O que a skill NÃO gera (regra crítica #10)

JSON/CLI de submissão do job (StartJobRun), Application EMR Serverless, IAM, Terraform/CDK. Só o scaffold de código + buildspec de empacotamento.

## Aprofundar

- Runtime EMR Serverless 7.x: [kb/aws/emr/concepts/emr-serverless.md](../../../kb/aws/emr/concepts/emr-serverless.md)
- `SparkSession.builder` + Iceberg + Glue Catalog: [kb/aws/emr/concepts/spark-session-emr.md](../../../kb/aws/emr/concepts/spark-session-emr.md)
- Decomposição ETL em EMR + diffs vs Glue: [kb/aws/emr/patterns/emr-etl-decomposition.md](../../../kb/aws/emr/patterns/emr-etl-decomposition.md)
- Deploy S3: [kb/aws/emr/patterns/emr-deploy.md](../../../kb/aws/emr/patterns/emr-deploy.md)
