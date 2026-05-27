# POC ODCS → Iceberg DDL — Findings (`results/findings.md`)

**Escopo:** premissas P1–P6 do plano POC (ODCS como fonte da verdade, PyIceberg + Glue, `datacontract` + Athena).

**Estado deste documento:** P1 e P5 foram **checados com evidência no repositório / execução local** (2026-05-06). P2, P3, P4 e P6 dependem de **conta AWS DEV** e dos artefatos em `results/` (`metadata-after-create.json`, `athena-smoke-test.txt`, saída de `datacontract test`, reexecução pós-ALTER); esses arquivos **não estão presentes** neste snapshot do workspace — as linhas abaixo registram o veredito **técnico** (código/contrato prontos) versus **operacional** (ainda a comprovar em DEV).

---

## Premissas

| ID | Premissa (resumo) | Resultado | Evidência / notas |
|----|---------------------|-----------|-------------------|
| **P1** | ODCS `customProperties` modela format-version, TBLPROPERTIES, partition spec, localização; schema oficial aceita; loader/renderer consomem sem ambiguidade. | **Atendida (local)** | Contratos `contracts/poc_table.v1.odcs.yaml` / `v2` usam `x-iceberg-*` no objeto `schema[]` com `physicalType: table`. `load_and_validate()` contra `odcs-v3.1.0.json` passa. `extract_iceberg_physical_spec_from_contract` + `render()` produzem `format_version=3`, tbl properties esperadas, partição `day(position_date)`, namespace Glue e `CreateTablePlan` com `format-version` injetado em `properties`. |
| **P2** | PyIceberg persiste `format-version=3` e TBLPROPERTIES no Glue / metadata Iceberg. | **Não evidenciado aqui** | `apply_create.py` + `metadata_snapshot.validate_format_version_and_tblproperties` implementam o check P2 e gravariam `results/metadata-after-create.json`. **Artefato ausente** neste clone — rodar CREATE em DEV e anexar snapshot. |
| **P3** | Athena lê a tabela criada via PyIceberg (compat cross-engine). | **Não evidenciado aqui** | `verify.py` passo 3 (`SELECT * ... LIMIT 1`). **Sem** `results/athena-smoke-test.txt` — executar com credenciais/workgroup DEV. |
| **P4** | `datacontract test` (servidor Athena) valida tabela vs contrato. | **Não evidenciado aqui** | `verify.py` integra `DataContract(...).test()`. Depende de tabela existente + servidor Athena no YAML. Sem log de teste arquivado em `results/`. |
| **P5** | `datacontract changelog` (JSON) produz diff parseável para o gerador de ALTER. | **Atendida (local)** | `results/changelog-v1-v2.json` contém `entries` com `type: "added"` em `schema.contract_driven_test.properties.speed_kmh` e metadados aninhados. `python src/changelog_to_alter.py results/changelog-v1-v2.json` emite um `AddColumnAction` coerente (`speed_kmh`, `double`, opcional). |
| **P6** | PyIceberg aplica `ADD COLUMN` via `update_schema()`; `datacontract test` fica verde após alinhar físico ao v2. | **Não evidenciado aqui** | `apply_alter.py` + re-`verify.py` cobrem o fluxo. Requer tabela já criada e execução pós-changelog; sem `metadata-after-alter.json` ou relatório de teste v2 neste `results/`. |

### Checklist rápido (template do plano)

- [x] **P1:** ODCS `customProperties` → loader/renderer; validação schema oficial **OK** (local).
- [ ] **P2:** PyIceberg CREATE → metadata com format-version e tblproperties — **pendente evidência AWS** (`metadata-after-create.json`).
- [ ] **P3:** Athena SELECT smoke — **pendente** (`athena-smoke-test.txt` ou saída de `verify.py`).
- [ ] **P4:** `datacontract test` verde — **pendente** (log / CI manual em DEV).
- [x] **P5:** Changelog JSON → `changelog_to_alter.py` — **OK** (arquivo + parser).
- [ ] **P6:** ALTER ADD COLUMN + teste v2 — **pendente evidência AWS**.

---

## Gotchas encontrados

1. **Caminho do schema no changelog:** o `datacontract changelog` usa o *nome* do objeto de schema na path (`schema.contract_driven_test.properties...`), alinhado ao campo `name` do objeto tabela no ODCS — o parser em `changelog_to_alter.py` pressupõe esse padrão; renomear só o `id` sem alinhar `name` pode exigir ajuste no regex ou no contrato.

2. **Chave `write_compression` vs convenções Iceberg:** o contrato POC usa `write_compression: zstd` em `x-iceberg-tblproperties`. O ecossistema Iceberg costuma preferir chaves com prefixo `write.parquet.*` / `write.parquet.compression-codec` conforme engine. Na P2, confirmar no `metadata.json` se o valor foi persistido e se engines o interpretam como desejado.

3. **Loader e raiz do repositório:** `odcs_loader.default_odcs_schema_path()` sobe diretórios até achar `.cursor/skills/data-contracts-builder/assets/schemas/odcs-v3.1.0.json` — a POC deve ser executada a partir do checkout `sdd-data-engineering` (não copiar só a pasta `poc-odcs-ddl` isolada sem o schema).

4. **Placeholders DEV no YAML:** `account: "000000000000"`, buckets e `stagingDir` são exemplos; falha de rede/permissão em P3–P4 é esperada até alinhar com o ambiente real (README da POC).

5. **P5 vs “apenas schema”:** o mesmo changelog marca `description`, `id`, `name`, `version` como `updated`; o escopo POC ignora isso no ALTER (só colunas adicionadas) — comportamento intencional em `parse_changelog`.

6. **PyIceberg dependency `s3fs` não vem com `pyiceberg[glue]`:** primeira tentativa de CREATE quebrou com `No module named 's3fs'`. Resolvido adicionando `pyiceberg[glue,pyarrow,s3fs]` em `requirements.txt`. Para Fase 2 / skill produtizada: declarar extras de I/O explicitamente, não confiar em transitivas.

7. **`s3.region` precisa estar nas TABLE properties, não só nas catalog properties:** GlueCatalog do PyIceberg não propaga `s3.*` props pro PyArrowFileIO que escreve `metadata.json`. Sintoma: `HTTP 400 / "Unable to resolve region for bucket"` mesmo com `AWS_REGION` exportado e `s3.region` no construtor. Fix em `apply_create.py`: `_s3_filio_props_from_catalog_props()` mescla S3 props nas table properties antes do `create_table`. Importante para Fase 2: investigar se isso é bug do GlueCatalog ou comportamento esperado da spec do FileIO.

8. **PyIceberg ainda não escreve `format-version=3` (apache/iceberg-python#1551):** tentativa de criar tabela com v3 falha imediato com `Writing V3 is not yet supported`. POC pinada em v2 — ainda funcional pra MoR deletes, mas **deletion vectors e variant type ficam fora do alcance** do executor PyIceberg. Implicação arquitetural pra Fase 2:
   - Se v3 for hard requirement no roadmap → PyIceberg sozinho não substitui Spark/Trino como executor de DDL.
   - Estratégia possível: **bootstrap híbrido** — primeira criação de tabela v3 via Spark/Glue Spark Job (1 vez por tabela), demais ALTERs via PyIceberg.
   - Ou: aceitar v2 como padrão até PyIceberg fechar a issue (sem ETA público).

9. **`datacontract-cli` usa o campo `server` como identificador, não `id`:** quando você passa `DataContract(server="<x>")`, a CLI compara contra `servers[].server`, não `servers[].id`. Isso **diverge da spec ODCS v3.1.0**, onde `id` é convencionalmente o identificador único do bloco e `server` é o hostname/endpoint. Sintoma: `Server '<id>' not found in data contract. Available servers: <lista de campos `server`>`. Fix em `verify.py`: priorizar `servers[].server` ao invés de `servers[].id` ao resolver o filtro pra `DataContract(...).test()`. Implicação pra Fase 2: ao gerar contratos automaticamente (ex: via skill), garantir que `server` e `id` carreguem o mesmo identificador estável OU adotar a convenção da CLI explicitamente. Evitar que o mesmo contrato funcione no `lint` mas falhe no `test`.

10. **`datacontract test` compara `physicalType` por string match exato (sem normalização de dialeto):** rodando contra Athena/Iceberg, 4 falhas surgiram por diferenças cosméticas:

    | Contrato (Iceberg-native)   | Athena reporta       | Causa do mismatch                  |
    |-----------------------------|----------------------|-------------------------------------|
    | `int`                       | `integer`            | Sinônimos não normalizados          |
    | `string`                    | `varchar`            | Sinônimos não normalizados          |
    | `timestamp`                 | `timestamp(6)`       | Precision implícita não considerada |
    | `decimal(10, 3)` (com espaço) | `decimal(10,3)`    | Whitespace na string não normalizado |

    POC fix: alinhar `physicalType` ao **dialeto Athena/Trino** (`integer`, `varchar`, `timestamp(6)`, `decimal(10,3)` sem espaço). Renderer `odcs_to_pyiceberg.py` ajustado pra aceitar `timestamp(N)` e `decimal(p,s)` sem espaço (regex `_TIMESTAMP_PRECISION_RE`).

    **Implicação arquitetural pra Fase 2 (importante):**
    - **Decisão de dialeto pro `physicalType` precisa ser feita explicitamente** quando a skill `data-contracts-builder` for produtizar esse fluxo. Opções:
       a. Adotar dialeto Athena (decisão da POC) — funciona com `datacontract test` out of the box, mas o contrato fica AWS-flavored.
       b. Adotar dialeto Iceberg-native — preserva neutralidade, mas exige PR upstream em `datacontract-cli` (adicionar tabela de equivalência) ou wrapper local que normaliza antes do test.
       c. Manter dois `physicalType` (um Iceberg, um Athena) via `customProperties` — over-engineering, mas máxima flexibilidade.
    - O **renderer ODCS → Iceberg** é robusto: aceita ambos os dialetos. Quem é estrito é o `datacontract test` (via soda-core) que faz string match.
    - **`datacontract-cli` é candidato a issue/PR** — comportamento atual gera falso positivo em qualquer projeto Iceberg-on-Athena.

11. **`datacontract-cli` exige env vars próprias `DATACONTRACT_S3_*` (não usa o credential chain padrão da AWS):** mesmo com `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_SESSION_TOKEN`/`AWS_REGION` exportados (que funcionam pro PyIceberg + boto3), `datacontract test` falha com `missing_access_key_id - AWS access key ID is required. Set the DATACONTRACT_S3_ACCESS_KEY_ID environment variable.`. Workaround: espelhar manualmente:
    ```bash
    export DATACONTRACT_S3_REGION="$AWS_REGION"
    export DATACONTRACT_S3_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID"
    export DATACONTRACT_S3_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY"
    export DATACONTRACT_S3_SESSION_TOKEN="$AWS_SESSION_TOKEN"
    ```
    Implicação pra Fase 2: skill produtizada deve documentar essas env vars OU encapsular o espelhamento (helper script ou wrapper Python que faz `os.environ.setdefault(...)` antes de chamar `DataContract.test()`).

---

## Recomendação

- [ ] **GO pleno (critério do plano: P1 + P2 + P4 + P6):** **não** — falta execução comprovada em Glue/Athena para P2, P4 e P6 neste workspace.
- [x] **GO com ressalvas:** **Sim, para a hipótese de modelagem e pipeline offline.** P1 e P5 estão demonstrados: ODCS oficial + extensão `x-iceberg-*` é válida e consumível, e o diff `datacontract changelog` é utilizável como input de `ADD COLUMN`. O código de CREATE/VERIFY/ALTER + snapshots está pronto para fechar P2–P4–P6 em uma conta DEV com um único ciclo documentado.
- [ ] **NO-GO:** **Não** com base no que existe no repo — não há falha reproduzida de PyIceberg/Glue; apenas ausência de corrida AWS arquivada.

**Próximo passo operacional:** em DEV, rodar a sequência do `README.md` (CREATE → snapshot → `verify.py` → changelog já salvo → `apply_alter` → `verify` com v2), preencher `metadata-after-create.json`, `athena-smoke-test.txt` e atualizar este arquivo com [x] nas premissas remanescentes ou marcar NO-GO se P2 falhar (critério bloqueador do plano).

---

## Custo estimado de produtização (Fase 2)

- Endurecer mapeamento ODCS → tipos Iceberg e propriedades (incl. nomes canônicos de TBLPROPERTIES, partition evolution).
- Estender `changelog_to_alter` além de `ADD COLUMN` (rename, drop, type change) com políticas explícitas.
- Skill `odcs-to-iceberg-ddl` ou integração no `data-contracts-builder` / CI: validação + geração de plano + opcionalmente apply gated.
- Observabilidade: drift `datacontract test` em pipeline, versionamento semver do contrato alinhado a migrações Iceberg.

Ordem de grandeza: **alguns dias a 1–2 sprints** conforme rigor de tipos, ambientes (dev/hml/prd) e governança de ALTER — alinhado à estimativa ~1 dia útil da POC **só de execução**, mais buffer se Glue/Athena exigirem tuning.
