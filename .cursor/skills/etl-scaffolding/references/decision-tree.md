# Decision Tree — qual runtime escolher?

Use este guia quando o usuário estiver indeciso sobre o runtime. Faça as perguntas de afunilamento abaixo e recomende com base nas respostas.

## Fluxograma textual

```
Precisa processar volume grande de dados (>1GB por execução ou >50M linhas)?
├── SIM → Precisa de customização profunda de runtime/libs/JARs Spark?
│          ├── SIM → EMR Serverless Spark  (runtime: emr-spark)
│          └── NÃO → AWS Glue ETL 5.0       (runtime: glue-etl)
│
└── NÃO → Execução é event-driven (em resposta a um evento) ou precisa de latência baixa (<1min)?
           ├── SIM → AWS Lambda (zip)        (runtime: lambda)
           └── NÃO → AWS Glue Python Shell   (runtime: glue-python-shell)
```

## Perguntas de afunilamento

1. **Volume de dados por execução?**
   - <100MB / <5M linhas → Python Shell ou Lambda
   - 100MB–1GB → Python Shell (com Polars) funciona; acima disso considere Spark
   - >1GB → Glue ETL ou EMR Spark

2. **Latência aceitável?**
   - Quase imediato (<1min) → Lambda
   - Alguns minutos → Python Shell ou Glue ETL
   - Dezenas de minutos a horas → Glue ETL ou EMR Spark

3. **Trigger?**
   - Evento (S3, API, SQS, EventBridge síncrono) → Lambda
   - Agendado (cron) → qualquer um serve; escolha pelo volume
   - Manual / orquestrador (MWAA, Step Functions) → qualquer um

4. **Destino?**
   - Iceberg no Data Lake Localiza → preferência por Glue ETL ou EMR Spark (se grande) ou Python Shell com Athena (se pequeno)
   - S3 Parquet simples → Python Shell (Polars) ou Lambda
   - Banco relacional (Redshift/RDS) → Python Shell geralmente

5. **Precisa de libs nativas exóticas ou versões Spark customizadas?**
   - SIM → EMR Serverless (você controla o release/imagem)
   - NÃO → Glue ETL (menos operação)

6. **Budget de tempo do Lambda permite?**
   - Lambda tem limite de 15min. Se a execução pode ultrapassar, NÃO use Lambda.

## Cenários comuns (atalhos)

| Cenário | Runtime recomendado |
|---|---|
| Diário, ler Kafka raw, gravar Iceberg silver, ~10M linhas/dia | `glue-etl` |
| Ingestão por hora, API externa → S3 Parquet, ~500K linhas | `glue-python-shell` + `engine=polars` |
| Webhook de terceiro dispara processamento de 1 arquivo pequeno | `lambda` + `engine=polars` + `destination=s3-parquet` |
| Build de uma tabela gold via SQL pesado no Athena | `glue-python-shell` + `engine=athena` |
| Pipeline ML com libs pesadas (torch, xgboost) e JAR customizado | `emr-spark` |
| Backfill grande de histórico (100+ dias em batch) | `emr-spark` ou `glue-etl` (escolha pela familiaridade do time) |

## Red flags — quando NÃO usar

- **Lambda** quando:
  - Execução pode passar de 15min (cold start + processamento).
  - Pacote zip passa de 250MB descomprimido (use container image, mas essa skill não suporta container na v1 → reconsidere).
  - Precisa de Spark (Lambda não tem Spark).
- **Glue Python Shell** quando:
  - Volume > 5–10GB (Polars trava por memória).
  - Precisa de Spark distribuído.
- **Glue ETL** quando:
  - Precisa de JAR/versão Spark que o Glue não oferece.
  - Precisa de cluster long-running (Glue Jobs são transientes).
- **EMR Spark** quando:
  - O ganho de customização não compensa a operação extra vs Glue ETL.
