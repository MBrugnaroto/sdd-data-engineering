# Convenções Compartilhadas — Data Lake Localiza

Convenções aplicadas a **todos** os runtimes. Os templates em `assets/common/` assumem estas convenções.

> **Convenções Localiza (layer naming, bucket, ambientes, auditoria, squad, e-mail)** vivem em uma KB dedicada:
> [.cursor/kb/platform-patterns/](../../../kb/platform-patterns/index.md) — fonte única de verdade, consumida por múltiplas skills.
> Este arquivo foca no que é **específico da skill `etl-scaffolding`** (CLI, event shape, build artifacts, logging helpers, coverage gate).

## Nomenclatura

Para `project_name`, `job_name`, `lib_name`, `database_name`, `table_name`, `table_name_kebab` e o segmento `squad` (path com `/`), consulte:

- [kb/platform-patterns/concepts/env-and-naming.md](../../../kb/platform-patterns/concepts/env-and-naming.md) — convenções gerais de nomes e e-mails
- [kb/platform-patterns/patterns/squad-and-ownership.md](../../../kb/platform-patterns/patterns/squad-and-ownership.md) — formato e segmentos do `squad`

Específico da skill:

| Item | Convenção | Exemplo |
|---|---|---|
| `migrations/` | `NNNN-descricao.sql`, numeração sequencial | `0001-create-table.sql`, `0002-add-column.sql` |

## Camadas do Data Lake

O time trabalha **conceitualmente** com a arquitetura Medallion (bronze / silver / gold), mas a nomenclatura oficial é `raw` / `context` / `semantic`. A skill aceita qualquer um dos dois vocabulários como input e **sempre normaliza para raw/context/semantic** (`LAYER_ALIASES` em `validators.py`).

O `source_layer` é derivado automaticamente em `ETLConfig.__post_init__` (`"context" if self.layer == "semantic" else "raw"`).

Regras canônicas e tabela de equivalência: [kb/platform-patterns/concepts/layer-naming.md](../../../kb/platform-patterns/concepts/layer-naming.md).

## Bucket pattern

Padrão canônico de buckets (dados + deploy de scripts/artefatos), incluindo landing zone, `s3://` vs `s3a://` e exemplos por runtime:
[kb/platform-patterns/patterns/bucket-and-path-conventions.md](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md).

Resumo para templates desta skill:

```text
Dados:   s3a://m7-us-east-1-{layer}{suffix}/{squad}/...
Landing: s3://m7-us-east-1-landing-zone{suffix}/...
```

- `{layer}`: `raw` | `context` | `semantic` (nunca bronze/silver/gold no path efetivo).
- `{suffix}`: `-hml` se `env != PROD`, senão vazio (prod **não tem** sufixo).
- `{squad}`: valor literal com barras (`/`).
- Em Lambda/Python Shell que gravam S3 Parquet direto (sem Iceberg), usa-se `s3://` no lugar de `s3a://`.

> O padrão antigo `m7-us-east-1-{layer}-zone{suffix}` (com `-zone` no meio) **está errado**: `-zone` só aparece no bucket `landing-zone`.

## Colunas de auditoria obrigatórias

Toda tabela final deve ter `dl_applied_by`, `dl_created_at`, `dl_updated_at`. Tipos, semântica e como preencher em MERGE/Iceberg: [kb/platform-patterns/concepts/audit-columns.md](../../../kb/platform-patterns/concepts/audit-columns.md).

Nos templates desta skill, `dl_applied_by` é preenchido a partir de `config.applied_by` (= nome do script).

## Logging

JSON estruturado via `python-json-logger`. Setup canônico e campos padronizados: [kb/platform-patterns/patterns/logging-and-exceptions.md](../../../kb/platform-patterns/patterns/logging-and-exceptions.md).

Específico desta skill:

- `setup_logging(level=INFO)` configura o root logger.
- `get_logger(__name__)` retorna o logger usado nos módulos gerados.
- Chame `setup_logging()` **uma vez** no entry point (`main()` ou `lambda_handler`).

## Hierarquia de exceções

Hierarquia canônica (`ETLException` → `DataValidationError` / `ExternalSystemError` e descendentes): [kb/platform-patterns/patterns/logging-and-exceptions.md](../../../kb/platform-patterns/patterns/logging-and-exceptions.md).

## Argumentos CLI padrão (runtimes não-Lambda)

| Argumento | Tipo | Default | Descrição |
|---|---|---|---|
| `--start-date` | YYYY-MM-DD | Ontem | Data inicial do range de processamento |
| `--end-date` | YYYY-MM-DD | Hoje | Data final do range |
| `--env` | string | `dev` | Ambiente: `dev` / `hml` / `prod` |
| `--evolve-schema` | flag | `false` | Executa schema evolution em vez do ETL |

Implementação: `argparse` + `parse_known_args()` (ignora args desconhecidos do Glue).

> **Nota:** o default `dev` em `--env` representa o ambiente local/development aceito pelo validator e pelos templates. Em nomes de recursos AWS canônicos Localiza aparecem apenas `hml` e `prod` — ver [kb/platform-patterns/concepts/env-and-naming.md](../../../kb/platform-patterns/concepts/env-and-naming.md).

> **Event shape (Lambda)**: consulte [kb/aws/lambda/concepts/lambda-event-shape.md](../../../kb/aws/lambda/concepts/lambda-event-shape.md) — não duplicamos aqui.

## Build artifacts

| Runtime | Artefatos |
|---|---|
| `glue-etl` | `pipeline/{job_name}.py`, `target/{job_name}-0.0.1-py3-none-any.whl`, `migrations.zip` |
| `emr-spark` | idem |
| `glue-python-shell` | idem |
| `lambda` | `{project_name}.zip` (pacote único com deps) |

## Deploy path S3

Estrutura canônica dos buckets de deploy (Glue scripts, EMR scripts, Lambda artifacts, Athena results) vive em [kb/platform-patterns/patterns/bucket-and-path-conventions.md](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md). Resumo dos layouts gerados por esta skill:

```
s3://m7-ds-glue-scripts{ENV}/data-lake/data-processing/{squad}/{table_name_kebab}/
├── scripts/
│   ├── {job_name}.py
│   └── {job_name}-0.0.1-py3-none-any.whl
└── migrations/
    └── migrations.zip
```

Em Lambda, o zip substitui os artefatos acima:

```
s3://m7-ds-lambda-artifacts{ENV}/{squad}/{project_name}/{project_name}.zip
```

(a infra/trigger de atualização da função Lambda **não** é gerada pela skill.)

## Coverage gate

Todos os runtimes têm gate de 80% em `pytest-cov`, enforçado pelo `.githooks/pre-push`. Pode ser pulado com `SKIP_TESTS=1 git push` (para emergências).
