---
name: etl-scaffolding
description: Gera uma estrutura de projeto completa e padronizada para trabalhos de Engenharia de Dados nos runtimes AWS Lambda (zip), AWS Glue ETL 5.0 (Spark), AWS Glue Python Shell 3.9 e EMR Serverless Spark. Use PROATIVAMENTE sempre que o usuário pedir para "criar", "iniciar", "bootstrap", "scaffold", "estruturar", "começar" ou "gerar esqueleto" de um projeto de ETL / ELT / EL / pipeline de dados, mesmo que não mencione explicitamente "AWS Glue" ou "EMR". Também dispare em frases como "novo job de processamento", "novo projeto Spark", "scaffold de Lambda para data lake", "novo pipeline Iceberg", "job novo no Glue". A skill cuida apenas da estrutura de código (pipeline, bibliotecas, testes, build, migrations, buildspec). Ela NÃO provisiona infraestrutura, triggers, IAM, cluster EMR ou deploy — isso fica a cargo do time de infra. Guia o usuário por um fluxo de perguntas adaptativo para evitar inconsistências entre runtimes (ex: não gera context.py para Lambda/Python Shell, não inclui GlueContext em EMR, etc.).
kb_domains:
  - aws
  - medallion
  - platform-patterns
  - data-contracts
---

# etl-scaffolding — Gerador de Estruturas de Projeto de Engenharia de Dados

Esta skill gera projetos ETL/ELT padronizados para os 4 runtimes AWS usados pela plataforma de Data Lake da Localiza. Ela elimina inconsistências sutis entre runtimes (bootstrap de Spark, presença de `GlueContext`/`Job`, estilo de entry point, parsing de argumentos, engine de processamento, estratégia de build).

## Escopo e limites

**Faz:**
- Gera estrutura de diretórios + arquivos de código, testes, build e migrations.
- Ajusta o scaffold ao runtime escolhido (ex: `context.py` só existe para Glue ETL e EMR Spark; em Glue ETL usa `GlueContext` + `Job`, em EMR usa `SparkSession.builder` puro).
- Conduz o usuário por perguntas adaptativas que variam conforme o runtime.

**Não faz:**
- Não cria recursos de infraestrutura (Lambda function, Glue Job, EMR Application, IAM roles, S3 buckets, EventBridge rules, SAM templates, Terraform, CDK).
- Não configura triggers de execução.
- Não faz deploy (o `buildspec.yml` é gerado para o usuário pluggar no CodeBuild, mas a pipeline de CI/CD em si não é provisionada).

Se o usuário pedir infra/triggers/deploy, explique educadamente esse limite e ofereça gerar apenas a estrutura de código.

## Runtimes suportados

| Runtime | Engine | Quando usar |
|---|---|---|
| `glue-etl` | Spark 3.5 / Python 3.11 (AWS Glue 5.0) | ETL de grande volume com Iceberg + Glue Catalog, lifecycle `Job.init/commit` |
| `emr-spark` | Spark / EMR Serverless | ETL de grande volume com Spark fora do Glue (customização de runtime/libs) |
| `glue-python-shell` | Polars **ou** Athena / Python 3.9 | Workloads pequeno/médio porte single-node, sem Spark |
| `lambda` | Polars **ou** Athena / Python 3.12 (zip) | Processamento pontual, curto, event-driven ou agendado |

Para comparação detalhada entre runtimes, consulte a matriz canônica em [../../kb/aws/runtime-matrix.md](../../kb/aws/runtime-matrix.md) (promovida para KB — consumida também por `pipeline-architect` e `aws-data-architect`).
Para ajudar o usuário a escolher, consulte `references/decision-tree.md`.

## Fluxo de execução

Quando a skill é acionada, siga **exatamente** esta sequência:

### Passo 1 — Identificar o runtime

Pergunte ao usuário qual runtime ele quer **primeiro**. Use o componente `AskQuestion` com as 4 opções acima + opção "não sei, me ajude a decidir" (se escolhida, leia `references/decision-tree.md` e faça 3-5 perguntas de afunilamento: volume de dados, latência aceitável, necessidade de Spark, destino final).

### Passo 2 — Coletar informações comuns

Para **todos os runtimes**, colete:

- `project_name` — slug em kebab-case (ex: `m7-ds-inventario-veiculos`). Valide com regex `^[a-z0-9]+(-[a-z0-9]+)*$`. Se inválido, peça para corrigir.
- `project_description` — uma frase curta.
- `author_name` e `author_email` — **tente primeiro** obter via `git config` (rode no CWD atual):
  ```bash
  git config --get user.name
  git config --get user.email
  ```
  Se ambos retornarem valores não-vazios, **use-os diretamente sem perguntar ao usuário** (apenas mostre no resumo do Passo 4 para ele confirmar). Se qualquer um dos dois estiver vazio, aí sim pergunte ao usuário apenas o(s) campo(s) faltante(s). Para `author_email`, o padrão é `@localiza.com` — aceite outros domínios com um aviso leve. Ver [../../kb/platform-patterns/concepts/env-and-naming.md](../../kb/platform-patterns/concepts/env-and-naming.md).
- `squad` — squad responsável (ex: `ll/ds/sp/hal`). Aceite texto livre com `/`.
- `env_default` — default `dev`.

### Passo 2.5 — Detectar contrato ODCS existente (auto-prefill)

Se existir um diretório `<cwd>/data-contracts/` com arquivos `*.odcs.yaml`, a skill oferece usar o contrato como fonte para pré-popular campos específicos do Passo 3 (`database_name`, `table_name`, `layer`, `squad`), evitando re-digitação e inconsistências entre contrato e projeto.

Execute:

```bash
python3 <skill-path>/scripts/odcs_loader.py <cwd>
```

O script varre `<cwd>/data-contracts/*.odcs.yaml` e imprime um resumo de cada contrato (nome, versão, database, table, layer, primary key, colunas). Se houver contratos:

1. **Nenhum match** → siga direto para o Passo 3 (perguntas interativas normais).
2. **1 ou mais matches** → mostre os resumos ao usuário e pergunte (`AskQuestion`): "Usar contrato existente para pré-popular campos?" — opções: (a) sim, contrato X; (b) nenhum, coletar manualmente.
3. **Se sim** → chame `contract_to_answers(contract)` (função do `odcs_loader.py`) e use o dict como **prefill**. No Passo 3, apresente os valores derivados ao usuário para **confirmação** (não os assuma silenciosamente — o contrato é a fonte declarativa, mas o usuário deve ratificar que o scaffold vai gerar para aquela tabela).

Campos prefill-áveis a partir do ODCS (derivação completa em [scripts/odcs_loader.py::contract_to_answers](scripts/odcs_loader.py)): `database_name`, `table_name`, `layer`, `squad`.

Campos **não** prefill-áveis (devem ser sempre perguntados): `runtime`, `engine`, `destination`, `project_name`, `project_description`, `include_schema_evolution`, `include_table_maintenance`, `env_default`.

Se o usuário rejeitar o prefill, siga o Passo 3 normal. Em ambos os caminhos, `validators.validate_config()` continua sendo o gate único antes de gerar.

### Passo 3 — Coletar informações específicas do runtime

Faça **apenas** as perguntas do runtime escolhido. Não pergunte algo que não se aplica.

> **Layer naming (vale para todos os runtimes abaixo que perguntam `layer`):** aceite input `bronze`/`silver`/`gold` **ou** `raw`/`context`/`semantic` e **sempre normalize para `raw`/`context`/`semantic`** antes de chamar o gerador. O validator já cuida disso via `LAYER_ALIASES`; confirme o valor normalizado no resumo do Passo 4. Regras completas em [../../kb/platform-patterns/concepts/layer-naming.md](../../kb/platform-patterns/concepts/layer-naming.md).

**Se `runtime` ∈ {`glue-etl`, `emr-spark`}:**

- `layer` — pergunte qual camada do Data Lake ele está escrevendo (ver nota acima sobre normalização).
- `database_name` — nome do database no Glue Catalog (snake_case).
- `table_name` — nome da tabela (snake_case).
- `include_schema_evolution` — default `true`. Se `true`, gera `migrations/0001-create-table.sql` + `schema_evolution_runner.py`.
- `include_table_maintenance` — default `true`. Se `true`, inclui chamada a `atlas.spark.iceberg.MaintenanceProcedureHandler` no pipeline.

**Se `runtime` == `glue-python-shell`:**

- `engine` — `polars` | `athena`. Determina a estrutura:
  - `polars` → Extract/Transform/Load (3 arquivos)
  - `athena` → `handler.py` único (estrutura reduzida)
- `layer` — ver nota de layer naming no início do Passo 3.
- `database_name` — nome do database.
- `table_name` — nome da tabela.
- `include_schema_evolution` — default `true`.

**Se `runtime` == `lambda`:**

- `engine` — `polars` | `athena`.
  - `polars` → Extract/Transform/Load (3 arquivos) invocados pelo `lambda_handler`.
  - `athena` → `handler.py` com `lambda_handler(event, context)` direto.
- `destination` — `s3-parquet` | `iceberg`. Só se for `iceberg` é que `database_name`/`table_name`/migrations se aplicam.
- Se `destination` == `iceberg`:
  - `layer` — ver nota de layer naming no início do Passo 3.
  - `database_name`, `table_name`.
  - `include_schema_evolution` — default `true`.
- Se `destination` == `s3-parquet`:
  - `s3_output_prefix` — caminho relativo sob o bucket da layer (opcional).

### Passo 4 — Mostrar resumo e confirmar

Antes de gerar, **mostre um resumo** em tabela e pergunte confirmação explícita (`confirmed` = yes/no). Se o usuário disser "não", volte ao passo anterior e permita ajuste.

### Passo 5 — Executar o gerador

Chame o script `scripts/generate.py` passando o caminho de um JSON de respostas:

```bash
python3 <skill-path>/scripts/generate.py \
    --answers <tmp-json-path> \
    --output-dir <cwd>
```

O JSON deve conter todas as respostas coletadas (mesmos nomes dos campos acima). O campo derivado `job_name` = `project_name.replace("-", "_")` é calculado automaticamente pelo validator se não for fornecido.

> **`--config` está deprecado** (compatibilidade temporária, será removido na 0.5.0). Use sempre `--answers`. Invocar com `--config` emite warning em stderr.

O script:
1. Valida o input (formato, opções válidas).
2. Resolve quais templates copiar (`assets/common/` + `assets/{runtime}/`).
3. Renderiza via Jinja2.
4. Escreve em `<cwd>/<project_name>/`.
5. Aplica `chmod +x` em `build.sh` e `.githooks/pre-push`.
6. Roda `git init` e `git config core.hooksPath .githooks` dentro do projeto.
7. Imprime resumo final com próximos passos.

### Passo 6 — Orientar próximos passos

Após a geração, **sempre** mostre ao usuário:

1. Caminho do projeto gerado.
2. Lista dos 3-5 arquivos principais que ele precisa customizar (ex: `pipeline/{job_name}.py`, `src/{job_name}_lib/etl/extract.py`).
3. Como rodar testes localmente.
4. Como rodar o build.

## Modo batch (full-batch, zero prompts)

Quando a skill é invocada por um agente automatizado (ex: `build-agent` processando um manifest de DESIGN, ou `/scaffold --answers file.json`), o caminho interativo (Passo 1 → 4) é pulado. O agente monta um JSON completo e chama:

```bash
python3 <skill-path>/scripts/generate.py \
    --answers <answers.json> \
    --output-dir <cwd>
```

Contrato do modo batch:

- **Zero prompts.** O script não pergunta nada ao usuário.
- **Todos os campos obrigatórios devem estar no JSON.** A lista depende do runtime escolhido — ver Passo 2 (comuns) e Passo 3 (específicos).
- **Validação acontece via `validators.validate_config()`** (mesmo gate do fluxo interativo). Se faltar qualquer campo obrigatório ou houver valor inválido, o script falha com **exit code 2** + mensagem listando todos os erros.
- **Erros de leitura** (arquivo inexistente, JSON inválido) retornam **exit code 3**.
- **Erros inesperados** durante a geração retornam **exit code 1**.

Workflow típico do agente batch:

1. Lê o contrato ODCS (se houver) via `odcs_loader.discover_contracts(cwd)`.
2. Deriva prefill via `odcs_loader.contract_to_answers(contract)`.
3. Merge com campos do manifest de DESIGN (`runtime`, `engine`, `destination`, `project_name`, flags).
4. Escreve JSON completo num arquivo temporário.
5. Chama `generate.py --answers <tmp> --output-dir <cwd>`.
6. Se exit code != 0, propaga erro; não tenta fallback interativo.

## Regras críticas — NÃO vi​ole

Estas são regras **policy-level** da skill (o que ela pode e não pode gerar). Invariantes por runtime (presença de `context.py`, estilo de entry point, imports de `atlas`, migrations condicionais) estão codificadas em [../../kb/aws/runtime-matrix.md](../../kb/aws/runtime-matrix.md) e enforçadas em `scripts/validators.py` + nos próprios templates. **Não duplicar aqui.**

1. **Classes `Transform` e `Load` são geradas com assinatura apenas (sem métodos pré-escritos)** — o usuário customiza conforme a demanda. Só `Extract` mantém `__post_init__` e `_run_query` como auxiliares porque são boilerplate puro.
2. **Nunca gere arquivos de infraestrutura** (SAM `template.yaml`, Terraform `.tf`, CDK, `serverless.yml`, `emr-step.json`, IAM policies). Se o usuário pedir, redirecione ao time de infra.
3. **Nomenclatura de camadas: `raw` / `context` / `semantic` (nunca `bronze` / `silver` / `gold` no output).** Aceite entrada em ambas as formas, mas **tudo que for escrito** (config JSON, nomes de bucket, paths, resumos) deve usar a forma canônica. Ver [../../kb/platform-patterns/concepts/layer-naming.md](../../kb/platform-patterns/concepts/layer-naming.md).

## Fronteira com `spark-iceberg-fixtures`

Esta skill gera um `tests/conftest.py` **mínimo** com fixtures Spark+Iceberg locais para `glue-etl`/`emr-spark`. Para fixtures mais avançadas (seeds de dados, snapshots controlados, configs de catálogo em teste), o usuário/desenvolvedor pode **rodar a skill `spark-iceberg-fixtures` separadamente** depois da geração, em cima do projeto já criado. As duas skills evoluem independentes; `etl-scaffolding` não invoca `spark-iceberg-fixtures` automaticamente.

## Referências (leia quando necessário)

Os `references/` desta skill são **thin-bridges** (~30-50 linhas): só o checklist específico do que a skill gera. O conhecimento canônico vive nas KBs linkadas em cada arquivo.

- `references/decision-tree.md` — ajude o usuário a escolher o runtime certo (single consumer desta skill).
- `references/glue-etl.md` — checklist de geração Glue ETL 5.0 + links para `kb/aws/glue/`.
- `references/emr-spark.md` — checklist de geração EMR Serverless + links para `kb/aws/emr/`.
- `references/glue-python-shell.md` — checklist de geração Python Shell 3.9 + link para `kb/aws/glue/concepts/python-shell.md`.
- `references/lambda.md` — checklist de geração Lambda zip + links para `kb/aws/lambda/patterns/data-job.md` e `kb/aws/lambda/concepts/lambda-event-shape.md`.
- `references/common-conventions.md` — resíduo específico da skill (CLI args, coverage gate, build artifacts) + links para `kb/platform-patterns/`.

Conhecimento canônico cross-skill:

- [../../kb/aws/runtime-matrix.md](../../kb/aws/runtime-matrix.md) — matriz comparativa dos 4 runtimes (promovida para KB).
- [../../kb/platform-patterns/](../../kb/platform-patterns/index.md) — layer naming, bucket pattern, auditoria, logging.
- [../../kb/data-contracts/](../../kb/data-contracts/index.md) — ODCS v3.1.0 spec (input opcional via `odcs_loader.py`).

## Estrutura da skill

```
etl-scaffolding/
├── SKILL.md               ← você está aqui
├── scripts/
│   ├── generate.py        ← orquestra a geração (--answers; --config deprecado)
│   ├── render.py          ← renderização Jinja2
│   ├── validators.py      ← valida inputs (gate único; exit 2 em modo batch)
│   └── odcs_loader.py     ← varre data-contracts/*.odcs.yaml para prefill (Passo 2.5)
├── references/            ← thin-bridges (30-50 linhas) com links para kb/
├── assets/
│   ├── common/            ← arquivos compartilhados entre runtimes
│   ├── glue-etl/
│   ├── emr-spark/
│   ├── glue-python-shell/
│   └── lambda/
└── evals/                 ← casos de teste da skill
```

## Convenções de caminho em `assets/`

Nos templates, usamos placeholders no nome de diretórios/arquivos:

- `__LIB__` → será substituído por `{job_name}_lib`
- `__JOB__` → será substituído por `{job_name}`
- Arquivos `.j2` são renderizados via Jinja2; outros arquivos são copiados literalmente.

Variáveis Jinja2 disponíveis no contexto de render:

```
project_name, project_description, job_name, lib_name,
author_name, author_email, squad, env_default,
runtime, engine, destination,
layer, database_name, table_name, table_name_kebab,
include_schema_evolution, include_table_maintenance,
s3_output_prefix
```

Campos ausentes (ex: `database_name` em Lambda com `destination=s3-parquet`) são `None` — use `{% if database_name %}` nos templates.
