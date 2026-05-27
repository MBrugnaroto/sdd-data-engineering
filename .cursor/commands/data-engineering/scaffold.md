---
name: scaffold
description: Thin wrapper — delega o scaffolding de projetos ETL/ELT (Glue ETL, Glue Python Shell, Lambda, EMR Serverless) para a skill etl-scaffolding
---

# /scaffold

Wrapper magro sobre a skill [`etl-scaffolding`](../../skills/etl-scaffolding/SKILL.md), a única fonte de geração de estruturas de projeto ETL no repo. Espelha o padrão de `/data-contract` (wrapper fino sobre `data-contracts-builder`).

## Uso

```bash
/scaffold [descrição | caminho/arquivo | flags]
```

## Exemplos

```bash
/scaffold "novo Glue ETL para fleet_positions"
/scaffold "Lambda Polars escrevendo em Iceberg para ingestão horária"
/scaffold "EMR Spark job processando telemetria"
/scaffold                                   # modo interativo puro
/scaffold --answers .cursor/tmp/answers.json  # modo batch (zero prompts)
```

## O que acontece

Invoca a skill `etl-scaffolding`, que conduz o fluxo adaptativo (runtime → info comuns → info específicas → resumo → geração) e produz `<cwd>/<project_name>/` contendo:

- `pipeline/<job_name>.py` (entry point apropriado ao runtime)
- `src/<job_name>_lib/etl/` (Args, Config, Context, Extract, Transform, Load — quando aplicável)
- `migrations/` (se destino Iceberg + `include_schema_evolution`)
- `tests/` (unit + integration)
- `build.sh`, `buildspec.yml`, `.githooks/pre-push`

## Integração com contrato ODCS

Se existir `<cwd>/data-contracts/*.odcs.yaml`, a skill detecta e oferece **prefill** automático de `database_name`, `table_name`, `layer` e `squad` a partir do contrato. O usuário confirma no resumo antes da geração.

No fluxo SDD, o `build-agent` pode invocar a skill em **modo batch** (ver [`agents/workflow/build-agent.md`](../../agents/workflow/build-agent.md) seção "ETL scaffolding integration"), derivando `answers.json` do contrato ODCS + campos do manifest de DESIGN.

## Relação com outros comandos

| Comando | Escopo |
|---------|--------|
| `/scaffold` | **Gera estrutura de projeto ETL** (Args/Config/Context/E/T/L, tests, build) |
| `/pipeline` | **Orquestração** (DAG, Workflows/Step Functions, triggers) — não gera projeto |
| `/data-contract` | **Gera contrato ODCS** — geralmente vem antes de `/scaffold` |

Se o usuário misturar intenções (ex: "crie um pipeline e o projeto"), prefira chamar `/data-contract` → `/scaffold` → `/pipeline` nessa ordem.

## Limites

A skill **não** provisiona infraestrutura (IAM, Lambda function, Glue Job, EMR Application, triggers, SAM/Terraform/CDK). Esses artefatos ficam a cargo do time de infra. Se o usuário pedir, explique o limite e ofereça apenas a estrutura de código.
