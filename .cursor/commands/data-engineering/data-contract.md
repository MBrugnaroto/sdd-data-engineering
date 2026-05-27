---
name: data-contract
description: Thin wrapper — delega a autoria/atualização de contratos ODCS para a skill data-contracts-builder
---

# /data-contract

Wrapper magro sobre a skill [`data-contracts-builder`](../../skills/data-contracts-builder/SKILL.md), a única fonte de geração de contratos ODCS v3.1.0 no repo.

## Uso

```bash
/data-contract <descrição | caminho/arquivo | DDL>
```

## O que acontece

Invoca a skill `data-contracts-builder`, que conduz o fluxo (interativo ou `--batch`) e produz `data-contracts/{db}.{table}.odcs.yaml` validado contra o schema oficial ODCS.

Para derivar suites de qualidade (GE/Soda) a partir de um contrato existente, use o comando `/data-quality` após o contrato estar pronto.
