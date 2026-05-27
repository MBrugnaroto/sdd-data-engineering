# Runtime: AWS Glue ETL 5.0 — checklist de geração

Conhecimento canônico (stack, Spark configs, decomposição, deploy) vive em [`../../../kb/aws/glue/`](../../../kb/aws/glue/index.md). Esta página lista **o que a skill `etl-scaffolding` efetivamente gera** quando `runtime=glue-etl`.

## Checklist da geração

A partir dos templates `assets/common/` + `assets/glue-etl/`, a skill escreve:

- `pipeline/{job_name}.py` — entry point com `main()` + `job()` + opcional `table_maintenance()`.
- `src/{job_name}_lib/args.py` — `argparse + parse_known_args` (nunca `getResolvedOptions`). Regra crítica #9.
- `src/{job_name}_lib/config.py` — `ETLConfig` com `output_bucket` Iceberg (padrão canônico vem de [bucket-and-path-conventions](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md)).
- `src/{job_name}_lib/context.py` — `GlueContext` + `Job` + `init_glue_spark_contexts`. Regra crítica #1. Existe **somente** aqui (não em emr-spark, python-shell, lambda).
- `src/{job_name}_lib/etl/{extract,transform,load}.py` — classes; só `Extract` tem `__post_init__` e `_run_query` (boilerplate). `Transform` e `Load` são assinaturas puras (regra crítica #8).
- `src/{job_name}_lib/utils/{logging,exceptions}.py` — thin wrappers sobre `python-json-logger` + hierarquia `ETLException` canônica ([logging-and-exceptions](../../../kb/platform-patterns/patterns/logging-and-exceptions.md)).
- `migrations/0001-create-table.sql` + `src/{job_name}_lib/utils/schema_evolution_runner.py` — **apenas** se `include_schema_evolution=true`. O runner é gerado com `applied_from="AWS Glue Spark Job"`.
- Chamada a `atlas.spark.iceberg.MaintenanceProcedureHandler` no pipeline — **apenas** se `include_table_maintenance=true` (regra crítica #6).
- `tests/` — `conftest.py` com fixtures Spark+Iceberg locais + stubs de teste para cada módulo.
- `buildspec.yml` — deploy dos artefatos para `s3://m7-ds-glue-scripts{env}/data-lake/data-processing/{squad}/{table_name_kebab}/` (pattern em [bucket-and-path-conventions](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md)).
- `build.sh`, `pyproject.toml`, `setup.cfg`, `.githooks/pre-push`, `.gitignore`, `README.md`.

## O que a skill NÃO gera (regra crítica #10)

Infra (Glue Job resource, IAM, triggers, Terraform/SAM/CDK). Apenas o scaffold de código.

## Aprofundar

- Padrões ETLConfig/decomposição: [kb/aws/glue/patterns/etl-pipeline.md](../../../kb/aws/glue/patterns/etl-pipeline.md)
- Spark configs Iceberg + Glue Catalog: [kb/aws/glue/concepts/spark-configs.md](../../../kb/aws/glue/concepts/spark-configs.md)
- Deploy S3 layout + CodeBuild: [kb/aws/glue/patterns/codebuild-deploy.md](../../../kb/aws/glue/patterns/codebuild-deploy.md)
