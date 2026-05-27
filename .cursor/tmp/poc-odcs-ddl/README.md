# POC: ODCS como source-of-truth para DDL Iceberg (PyIceberg)

Diretório **descartável** (`.cursor/tmp/`) — não integra ao scaffolding nem às skills do SDD.

## Objetivo

Validar com **uma tabela nova em DEV** que:

1. O estado físico desejado (partição, `TBLPROPERTIES`, format version, localização) pode ser modelado no contrato ODCS (`customProperties`).
2. É possível gerar e aplicar `CREATE TABLE` Iceberg via **PyIceberg** no Glue Catalog.
3. **`datacontract test`** (servidor Athena) valida a tabela contra o contrato.
4. Mudanças de schema entre v1 e v2 podem ser detectadas com **`datacontract changelog`** e traduzidas em `ALTER` (escopo mínimo: **ADD COLUMN**) aplicável via PyIceberg.

Se essas premissas se confirmarem, há evidência para evoluir o runtime de DDL no framework SDD; se alguma falhar, o `results/findings.md` documenta onde parou.

## Estrutura

| Caminho | Uso |
|---------|-----|
| `contracts/` | Contratos ODCS v1/v2 da tabela POC |
| `src/` | Scripts Python (loader, renderer, apply, verify) — preenchidos nas próximas etapas da POC |
| `results/` | Artefatos de execução (`metadata-*.json`, smoke Athena, `findings.md`) |

## Pré-requisitos

- Conta **AWS DEV** acessível (`~/.aws/credentials` ou variáveis de ambiente).
- **Glue Catalog**: database de destino (ex.: `m7_dl_context_poc`) ou permissão para criá-lo.
- **Bucket S3** gravável pelo mesmo principal (prefixo da tabela).
- **Athena**: workgroup DEV configurado para `datacontract test` apontar ao catálogo correto.

## Variáveis de ambiente (parâmetros da POC)

| Variável | Descrição |
|----------|-----------|
| `AWS_PROFILE` | Perfil AWS (opcional se usar credenciais default/env). |
| `AWS_REGION` | Região (ex.: `us-east-1`). |
| `POC_GLUE_DATABASE` | Nome do database no Glue Catalog. |
| `POC_S3_BASE` | Prefixo/base S3 para a localização da tabela (sem barra final desnecessária — o código da POC normalizará). |

Ajuste também o contrato ODCS (servidor Glue/Athena e `x-iceberg-location`) para bater com o ambiente real.

## Instalação

Na raiz desta pasta:

```bash
cd .cursor/tmp/poc-odcs-ddl
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Instruções de execução (fluxo alvo)

Quando os scripts em `src/` estiverem presentes, o fluxo esperado é:

1. **CREATE** — Carregar `contracts/poc_table.v1.odcs.yaml`, renderizar plano PyIceberg e criar a tabela no Glue.
2. **Inspecionar** — Salvar snapshot de `metadata.json` em `results/metadata-after-create.json`.
3. **Verificar** — Rodar `datacontract test` + smoke `SELECT * ... LIMIT 1` no Athena; registrar saídas em `results/`.
4. **Evoluir** — Comparar v1 e v2 com `datacontract changelog`, aplicar `ADD COLUMN` via PyIceberg, re-rodar `test` e atualizar `results/findings.md`.

Comandos exatos (`python -m ...` ou `datacontract ...`) serão documentados nos docstrings/README à medida que cada script for adicionado.

## Critério de sucesso (resumo)

- **GO** forte se criar tabela com format-version e propriedades desejadas, `datacontract test` verde, e `ADD COLUMN` fechar o drift.
- **NO-GO** se PyIceberg/Glue não persistirem format-version ou `TBLPROPERTIES` críticas — nesse caso a hipótese de DDL 100% via contrato precisa ser revista.

## Referência

Detalhes de premissas (P1–P6), encoding `customProperties` e escopo fora da POC estão no plano de trabalho anexado ao ticket (não versionado neste repositório como fonte única).
