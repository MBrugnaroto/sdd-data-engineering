---
name: data-contracts-builder
description: Gera e atualiza contratos de dados seguindo o Open Data Contract Standard (ODCS) v3.1.0, produzindo YAML (ou JSON quando pedido) validado contra o schema oficial. Use PROATIVAMENTE sempre que o usuário pedir para "criar", "gerar", "escrever", "atualizar", "evoluir", "bumpar versão", "documentar" ou "publicar" um contrato de dados / data contract / ODCS / data product spec, mesmo que não cite "ODCS" explicitamente. Também dispare em frases como "quero documentar essa tabela antes de criar o job", "preciso do contrato desse dataset", "evoluir esse contrato — entrou uma coluna nova", "gerar contrato a partir do DDL", "adicionar qualidade a esse contrato", "o schema mudou, atualiza o contrato". Na plataforma M7-DS, o contrato de dados vem ANTES da skill `etl-scaffolding` (contrato é input do desenvolvimento), mas a skill também cobre o caminho reverso (projeto já existe → gerar contrato a partir do DDL). A skill conduz o usuário por perguntas adaptativas para evitar inconsistências (id determinístico, versão via semver, validação contra schema oficial).
---

# data-contracts-builder — Gerador de Contratos de Dados ODCS v3.1.0

Esta skill gera contratos de dados padronizados seguindo o **Open Data Contract Standard (ODCS) v3.1.0**, produzindo YAML validado contra o schema oficial. Foi pensada para o fluxo M7-DS da Localiza, onde o contrato é o **input** do desenvolvimento de jobs de ETL.

## Filosofia

> **O contrato de dados vem antes do código.** Ele é o artefato que alinha produtor e consumidor: define nome, domínio, schema, qualidade e SLA *antes* de qualquer linha de código ser escrita. A skill `etl-scaffolding` usa esse contrato como insumo.

Há casos legítimos em que o projeto já existe e o contrato vem depois (ex: retrofit de tabelas legadas). A skill cobre ambos os fluxos.

## Escopo

**Faz:**
- Cria contratos novos do zero (modo interativo com perguntas adaptativas).
- Atualiza contratos existentes, calculando diff vs versão anterior, sugerindo bump semver (MAJOR/MINOR/PATCH) e mantendo `contractCreatedTs` intacto enquanto atualiza `contractUpdatedTs`.
- Parseia DDL Iceberg (`CREATE TABLE ... `) para preencher o schema automaticamente via `sqlglot`.
- Sugere regras de qualidade via heurísticas de nome/tipo (`_id`, `_pk`, `email`, `cpf`, `cnpj`, `created_at`, etc.).
- Valida o contrato final contra o **JSON Schema oficial do ODCS v3.1.0** (bundled em `assets/schemas/`) + lint Localiza.
- Gera UUID v5 **determinístico** (`{tenant}/{domain}/{dataProduct}/{name}`) para que o mesmo dataset sempre tenha o mesmo `id`.
- Auto-detecta informações do projeto quando executado dentro de um scaffold do `etl-scaffolding` (sempre confirmando com o usuário antes de usar).

**Não faz:**
- Não registra contratos em catálogos externos (datahub, amundsen, collibra). Apenas gera o arquivo.
- Não executa as regras de qualidade (isso é responsabilidade da engine — default: Great Expectations).
- Não provisiona servidores/recursos (Glue, Athena, S3). Apenas descreve-os no contrato.
- Não roda o gerador do `etl-scaffolding`. Entrega o contrato; o dev chama `etl-scaffolding` em seguida.

## Modos de execução

A skill tem **dois modos** de execução, e a escolha deve ser explícita.

### Interactive (default)

O agente conduz o usuário pelos 13 passos abaixo com `AskQuestion`, montando um `answers.json` incrementalmente. É o caminho para criação/atualização guiada, quando há humano na loop podendo responder perguntas.

Invocação típica (feita pelo agente no final do questionário):

```bash
python3 <skill-path>/scripts/generate.py \
    --answers <tmp-answers.json> \
    --output-dir "$(pwd)"
```

### Batch

O `answers.json` já vem **pronto** (CI, retrofit em massa, chamada programática por outra skill como `etl-scaffolding`, ou eval determinístico). A skill **não pergunta nada** — apenas valida, enriquece, renderiza e grava.

Invocação:

```bash
python3 <skill-path>/scripts/generate.py \
    --answers <answers.json> \
    --output-dir "$(pwd)" \
    --batch
```

Comportamento específico do `--batch`:

1. Antes de qualquer enrich/render, valida `answers.json` contra [assets/schemas/answers.schema.json](assets/schemas/answers.schema.json) (JSON Schema Draft 2020-12).
2. Se a validação falhar, o script imprime erros estruturados em stderr (caminho + mensagem + `missing: <campo>` quando aplicável) e **sai com exit code `2`**. Nada é gravado.
3. Em seguida, corre o mesmo fluxo de enrich + render + lint Localiza que o modo interactive — a diferença é **apenas** a pré-validação e a ausência de perguntas.

**Regra absoluta:** em `--batch`, **nunca** caia em modo interactive silenciosamente. Se faltar um campo obrigatório, o comportamento correto é **erro estruturado** (exit 2), não perguntar ao usuário. O contrato de uso do batch é "JSON completo ou falha" — sem meio termo.

Casos de uso principais:

- **Retrofit em massa:** script que lê N DDLs legadas e gera N contratos de uma vez.
- **CI:** valida que um `answers.json` versionado no repo continua gerando contrato válido após mudanças de schema/lint.
- **Evals determinísticos:** casos de teste em [evals/evals.json](evals/evals.json) que exercitam caminhos específicos do enrich (ex: auto-injeção das colunas de auditoria) sem precisar simular o questionário inteiro.
- **Chamada programática por outra skill:** `etl-scaffolding` pode montar um `answers.json` mínimo auto-detectado do projeto e pedir o contrato via batch, sem interrupção.

## Fluxo de execução

Quando a skill é acionada em **modo interactive**, siga **exatamente** esta sequência. (No modo batch, o `answers.json` já vem montado — estes passos descrevem como o agente o monta quando há humano na loop.)

### Passo 0 — Detectar o modo

Identifique se é **criação** ou **atualização**:

1. Procure na CWD do usuário e em subpastas (`data-contracts/`, `docs/data-contracts/`) por arquivos `*.odcs.yaml` / `*.odcs.yml` / `*.odcs.json`. Importante: `docs/data-contracts/` é aceito **apenas para leitura** (contratos legados criados fora da convenção atual). Novas gravações sempre vão para `$(pwd)/data-contracts/`.
2. Se encontrar **e** o usuário mencionou "atualizar", "evoluir", "bumpar", "nova coluna", "schema mudou" → **modo atualização**.
3. Se não encontrar ou usuário disser "novo", "criar", "gerar do zero" → **modo criação**.
4. Ambíguo? Pergunte ao usuário com `AskQuestion`.

### Passo 1 — Auto-detectar contexto do projeto (sempre confirmar!)

Se a CWD parece ser um projeto M7-DS (existe `pyproject.toml`, `pipeline/`, `migrations/`), **tente** extrair:

- `project_name` → nome do diretório pai ou do `[project]` em `pyproject.toml`.
- `author_name`, `author_email` → `git config --get user.name` / `user.email`.
- `squad` → README.md (regex `ll/ds/...`), último segmento do path, ou git blame em `pyproject.toml`. Usado apenas para **derivar** o path S3 dos servers e sugerir opções para `team.name`; **não** é persistido no contrato (nem em `customProperties`, nem em campo dedicado).
- `database_name`, `table_name` → parsing de `migrations/*.sql` (procurar `CREATE TABLE <db>.<table>`).
- `layer` → parsing do path S3 em `LOCATION` na DDL (`m7-us-east-1-{layer}-layer-*`).
- `schema_columns` → parsing completo da DDL via `sqlglot` (ver Passo 3).

**Sempre** mostre em tabela o que foi detectado e peça confirmação explícita. **Nunca** assuma silenciosamente. Exemplo:

```
Detectei do projeto:
  project_name:  m7-ds-inventario-veiculos
  author:        fulano.de.tal <fulano.de.tal@localiza.com>
  squad:         ll/ds/sp/hal
  database:      m7_dl_context_hal
  table:         inventario_veiculos
  layer:         context (derivado de 's3://m7-us-east-1-context-layer-hml/...')
  schema:        7 colunas (vehicle_id, position_date, latitude, longitude, dl_applied_by, dl_created_at, dl_updated_at)

As informações acima estão corretas? [sim / ajustar]
```

**Padrão de nome de database na M7-DS:** `m7_dl_{layer}_{domain}` (ex: `m7_dl_semantic_ds`, `m7_dl_semantic_hal`, `m7_dl_context_op`, `m7_dl_raw_ds`). Ao **sugerir** um nome de database — seja no modo criação quando o usuário só informou layer/domain, seja quando precisar oferecer alternativa — use esse padrão. Ao **detectar** via DDL, aceite o valor que estiver na DDL como fonte da verdade (pode ser legado fora do padrão); se estiver fora do padrão, mencione isso ao usuário mas não force a mudança — o contrato deve refletir a realidade.

### Passo 2 — Coletar Fundamentals (seção obrigatória)

Campos **obrigatórios** que precisam estar presentes:

| Campo | Como obter | Default/validação |
|---|---|---|
| `apiVersion` | Fixo | `v3.1.0` |
| `kind` | Fixo | `DataContract` |
| `id` | **Gerado determinístico** | UUID v5 de `{tenant}/{domain}/{dataProduct}/{name}` — ver `scripts/id_generator.py` |
| `name` | Derivado | `{database_name}_{table_name}_v1` (ou perguntar se usuário quiser custom) |
| `version` | Pergunta (default `1.0.0`) | Semver |
| `status` | `AskQuestion` | `proposed` / `draft` / `active` (default `draft`) |
| `domain` | **Sempre pergunta** | Pergunte qual é o domínio de negócio do dataset. **Nunca** derive automaticamente do squad path — o domínio é uma decisão editorial do dono do dado. **Sempre ofereça como sugestão** a lista base de domínios M7-DS em uso hoje: `ll` (Localiza), `ds` (IoT Data Stream), `sp` (Special Projects), `hal` (Hardware Abstract Layer), `cs` (Customer Success), `op` (Operation), `sc` (Service Core), `it` (IoT Edge) — mais uma opção "outro (digite)", porque a lista **não é fechada**. Aceite também nomes de negócio mais descritivos se o usuário preferir. |
| `dataProduct` | Derivado | `{database_name}.{table_name}` |
| `description.purpose` | Pergunta (obrigatório) | Texto livre, 1-2 frases |

Opcional mas recomendado perguntar (sem bloquear):
- `tenant` — **não** assuma `Localiza` por default. Perguntar; se usuário não souber, omitir (campo é opcional no ODCS).
- `description.limitations`, `description.usage`
- `tags` — sugerir `[domain, layer]` como default.

### Passo 3 — Coletar Schema (seção obrigatória)

Duas fontes possíveis, nesta ordem de preferência:

**3a. DDL SQL Iceberg (principal):**
Se existir `migrations/*.sql` no projeto, use `scripts/introspect_sql.py` para extrair:
- Objeto (table): `name`, `physicalName`, `physicalType=table`, `dataGranularityDescription` (pergunta ao usuário — **obrigatório** neste projeto).
- Properties (cols):
  - `id` → `{name}_prop`
  - `name` → nome da coluna
  - `logicalType` → mapeado do tipo SQL (`int` → `integer`, `string/varchar` → `string`, `double/decimal` → `number`, `date` → `date`, `timestamp` → `timestamp`, `boolean` → `boolean`, etc.)
  - `physicalType` → tipo SQL original (`int`, `double`, `timestamp`, etc.)
  - `description` → **sempre perguntar** (obrigatório neste projeto; nunca deixar `null`)
  - `partitioned`, `partitionKeyPosition` → derivado da cláusula `PARTITIONED BY`
  - `primaryKey`, `primaryKeyPosition` → perguntar (DDL Iceberg normalmente não tem PK declarada)
  - `required` → default `true` para colunas de PK e `dl_*` (colunas de auditoria); `false` para o resto
  - `criticalDataElement` → perguntar só se `tenant` for informado (contexto regulatório)

**3b. Manual (fallback):**
Se não houver DDL ou usuário preferir, coleta coluna por coluna via `AskQuestion` em loop. Mínimo: `name`, `logicalType`, `physicalType`, `description`.

Em ambos os casos, **nunca** pule `description` por coluna — é **obrigatório** na convenção Localiza. Se o usuário não souber, pergunte a ele. Não invente descrições.

**3c. Colunas de auditoria obrigatórias (auto-injetadas):**

Toda tabela do data lake M7-DS tem, por convenção, três colunas de auditoria de lineage operacional:

| Coluna | logicalType / physicalType | Significado |
|---|---|---|
| `dl_created_at` | `timestamp` | Quando o registro foi criado no data lake |
| `dl_updated_at` | `timestamp` | Última atualização do registro no data lake |
| `dl_applied_by` | `string` | Processo/job responsável pela última gravação |

Se o usuário **não** informar essas colunas (nem aparecerem no DDL), a skill as **injeta automaticamente** ao final da lista de `properties` de cada objeto do `schema`, com `required: true` e descrição canônica. Isso é feito por `scripts/generate.py` (função `_ensure_audit_columns`) — você **não** precisa perguntar ao usuário se ele quer, nem pedir confirmação: é convenção da plataforma.

O que você **deve** fazer:
- Se o usuário listou todas as 3 manualmente → respeite o que ele deu; o enrich só injeta o que falta e preenche metadados canônicos ausentes (ver abaixo).
- Se o usuário listou só `dl_created_at` (ou qualquer subconjunto) → o enrich injeta as que faltam. Não pergunte ao usuário pelas outras — a lista canônica é fixa.
- Se o usuário não listou nenhuma → o enrich injeta as 3 no final.

**Nunca pergunte ao usuário pela `description` (ou `logicalType`/`physicalType`/`required`) das colunas de auditoria `dl_*`.** A semântica dessas três colunas é fixa por convenção da plataforma — a skill tem as descrições canônicas em `AUDIT_COLUMNS` (em `scripts/generate.py`) e o `_ensure_audit_columns` faz o backfill silencioso de qualquer campo ausente em colunas `dl_*` que o usuário tenha declarado com metadados parciais (ex: usuário disse só `dl_created_at (timestamp)` → enrich preenche `description`, `logicalType`, `physicalType`, `required` com os valores canônicos e preserva qualquer campo custom que o usuário tenha posto). Se o usuário informar uma `description` própria, ela é respeitada; se não informar, usa a canônica — sem travar o fluxo em `AskQuestion`.

Após gerar o contrato, **avise o usuário** no resumo final quais colunas foram injetadas automaticamente (o script imprime `ℹ️` em stderr para cada coluna injetada do zero — repasse essa informação no seu resumo). Backfills silenciosos de metadados em colunas já declaradas pelo usuário não precisam ser anunciados.

Se o usuário disser explicitamente "não quero essas colunas de auditoria", explique que é convenção obrigatória da plataforma e que o lint vai reprovar o contrato. Se ele insistir, deixe claro que ele está saindo da convenção e que o contrato não vai passar no `validate.py --localiza`.

### Passo 4 — Qualidade (seção recomendada, default ON com sugestões)

Pergunte `AskQuestion`:

> Quer que eu sugira regras de qualidade baseadas no schema? [sim/não/mínimo]
> - **sim**: gera ~3-10 regras automáticas (ver `references/dq-heuristics.md`)
> - **mínimo**: gera só `rowCount > 0` no schema-level
> - **não**: pula seção inteira (seção não é obrigatória)

Se sim/mínimo, chame `scripts/quality_suggester.py`. Default engine é `greatExpectations` quando o usuário pedir custom; regras simples usam `type: library`.

Regras sugeridas heurísticas:
- Coluna `_id` / `_pk` / `primaryKey=true` → `nullValues mustBe 0` + `duplicateValues mustBe 0`
- Coluna `dl_created_at`, `dl_updated_at`, `dl_applied_by` → `nullValues mustBe 0`
- Coluna `email` → `invalidValues` com `pattern` regex de email
- Coluna `cpf` → `invalidValues` com `pattern` `^\d{11}$|^\d{3}\.\d{3}\.\d{3}-\d{2}$`
- Coluna `cnpj` → `invalidValues` com `pattern` `^\d{14}$|^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$`
- Schema-level → `rowCount mustBeGreaterThan 0`

O usuário pode sempre adicionar/remover regras manualmente no YAML depois.

### Passo 5 — Servers (seção recomendada, default OFF)

Pergunte:

> Quer incluir a seção de servers (onde os dados fisicamente moram)? [sim/não]

Se sim, pergunte em quais **ambientes** existe (`dev`, `uat`, `prod`). Para cada ambiente, gere **dois** servers automaticamente:

- `glue_<env>` (type=`glue`): `account`, `database=database_name`, `location=s3://m7-us-east-1-{layer}-layer-{env_short}/{squad}/{table}` (`env_short` = `hml` para dev/uat, `prod` para prod — validar com usuário), `format=parquet`.
- `athena_<env>` (type=`athena`): `schema=database_name`, `catalog=AwsDataCatalog`, `regionName=us-east-1`, `stagingDir=s3://m7-athena-results-{env}/`.

Peça confirmação explícita dos valores antes de gravar.

### Passo 6 — Support (seção obrigatória)

Campos **obrigatórios**: `channel`, `description`, `tool`.

Default pré-preenchido:
```yaml
support:
  - id: general_support
    channel: data-contract-support
    tool: teams
    description: Canal de dúvidas gerais de Data Contracts
    scope: interactive
```

Pergunte se o usuário quer **adicionar** mais canais (ex: canal específico da squad). Não remova o default geral.

### Passo 7 — Team (seção obrigatória)

Campos **obrigatórios**: `team.name`, `team.description`, `team.customProperties.businessOwner`, `team.customProperties.technicalOwner`.

**Regra crítica sobre `team.name`:**

O squad path (ex: `ll/ds/sp/hal`) usa `/` como **separador hierárquico** — cada segmento é um código da organização (`ll` = Localiza, `ds` = IoT Data Stream, `sp` = Special Projects, `hal` = Hardware Abstract Layer). Em `team.name`, queremos **apenas 1 segmento** — o que identifica qual dessas áreas é a dona do dado na prática.

**Sempre pergunte ao usuário** qual segmento representa a squad:

```
Detectei o squad path: ll/ds/sp/hal

Qual segmento representa o time responsável pelo dataset?
  [1] ll   — Localiza
  [2] ds   — IoT Data Stream
  [3] sp   — Special Projects
  [4] hal  — Hardware Abstract Layer
  [5] outro (digite)
```

**Nunca** grave o path completo com `/` em `team.name`. Nunca substitua `/` por `-` (ex: ❌ `ll-ds-sp-hal`). O valor final deve ser **um único token sem barra nem hífen de separador** (ex: `hal`, `ll`, `ds`).

**Responsáveis de negócio e técnico (obrigatório):**

Sempre pergunte separadamente **os dois papéis abaixo** e grave em `team.customProperties`:

```
Quem é o **responsável de negócio** (Business Owner) pelo dado?
  — pessoa que responde pelo significado, definição e regras de negócio do dataset.
  [nome completo + e-mail corporativo]

Quem é o **responsável técnico** (Technical Owner) pelo dado?
  — pessoa que responde pelo pipeline, qualidade técnica e infraestrutura.
  [nome completo + e-mail corporativo]
```

Eles **não** entram em `team.members` com `role` — ficam em `team.customProperties` com chaves explícitas `businessOwner` e `technicalOwner`, porque são papéis únicos e obrigatórios por dataset (diferente de `members[]` que é um elenco aberto e **opcional**).

**Estrutura final esperada (caminho default, sem `members`):**

```yaml
team:
  name: hal                        # ← 1 segmento só, nunca path com /
  description: "Squad HAL — responsável pelos dados de X."
  customProperties:
    - property: businessOwner
      value: "Fulano de Tal <fulano.tal@localiza.com>"
      description: "Responsável de negócio pelo dataset."
    - property: technicalOwner
      value: "Beltrano Silva <beltrano.silva@localiza.com>"
      description: "Responsável técnico pelo dataset."
```

Se — **e somente se** — o usuário mencionar membros explicitamente (ex: "coloca a Fulana como Data Steward", "adiciona o Beltrano no elenco"), então inclua `members[]`:

```yaml
  members:                         # SÓ incluir se o usuário pedir
    - username: fulana@localiza.com
      name: "Fulana de Tal"
      role: Data Steward
```

**Defaults:**
- `team.name` → **pergunta** (sempre, usando segmentos detectados do squad como opções).
- `team.description` → **pergunta** (ex: "Squad HAL — responsável pelo dataset de inventário de veículos").
- `team.customProperties.businessOwner` → **pergunta** (obrigatório, não pule).
- `team.customProperties.technicalOwner` → **pergunta** (obrigatório; sugira o autor do `git config` como ponto de partida, mas confirme).
- `team.members` → **não perguntar**, **não** preencher automaticamente com o autor do `git config`. Business/Technical Owner já cobrem o papel de responsabilidade. Só inclua `members` se o usuário mencionar pessoas específicas a colocar no elenco (ex: Data Steward, Data Scientist). É um campo opcional e, no caminho default, o contrato sai **sem** a chave `members`.

Business Owner e Technical Owner podem ser a mesma pessoa? **Sim**, se o usuário confirmar explicitamente. Não force pessoas diferentes, mas também não assuma — pergunte.

### Passo 8 — SLA (seção obrigatória)

Pelo menos uma `slaProperty` deve ser definida. Sugira um conjunto mínimo baseado em heurística:

Se tem coluna `dl_created_at` ou `dl_updated_at`:
```yaml
slaProperties:
  - id: main_frequency
    property: frequency
    value: 1
    unit: d
    element: <table>.dl_updated_at
  - id: main_latency
    property: latency
    value: 24
    unit: h
    element: <table>.dl_updated_at
```

Pergunte se quer adicionar `retention`, `timeOfAvailability`, `generalAvailability`, `endOfSupport`, `endOfLife`.

### Passo 9 — Seções opcionais (default OFF, perguntar rápido)

Para cada uma, pergunte uma única vez: "Quer incluir seção de X?" (default "não"):

- **References** (relacionamentos FK entre propriedades)
- **Data Quality avançada** (regras `sql` ou `custom` além das heurísticas já coletadas)
- **Pricing**
- **Roles** (IAM roles)

Não force. Se o usuário disser "não" pra tudo, o contrato ainda é válido.

### Passo 10 — Custom & Other Properties (seção obrigatória)

Sempre inclua **exatamente** estas três properties (nem mais, nem menos no default):

```yaml
customProperties:
  - property: contractCreatedTs
    value: "<ISO8601 UTC agora>"
  - property: contractUpdatedTs
    value: "<ISO8601 UTC agora>"
  - property: targetLayer
    value: <layer>           # raw/context/semantic — convenção Localiza
```

**Não** adicione `squad` em `customProperties`. O squad-path (ex: `ll/ds/sp/hal`)
é input de derivação (serve para montar o path S3 dos servers e sugerir
`team.name`), mas **não** é persistido no contrato — a responsabilidade pelo
dado já fica expressa em `team.name` + `team.customProperties.businessOwner` /
`technicalOwner`. Manter `squad` em `customProperties` só duplicaria
informação e aumentaria superfície de divergência em updates.

Properties extras (ex: `cdcStrategy`, `refreshSchedule`, `piiPresent`) só
devem ser incluídas se o usuário pedir explicitamente ou se a convenção do
projeto exigir — o default é só os três de cima.

Em **atualização**, preserve `contractCreatedTs` original e sobrescreva apenas `contractUpdatedTs`.

### Passo 11 — Renderizar, validar, mostrar diff

1. Renderize o YAML via `scripts/render.py` (usa Jinja2 + templates em `assets/templates/`).
2. Valide contra `assets/schemas/odcs-v3.1.0.json` via `scripts/validate.py`. Se falhar, mostre o erro, volte ao passo correspondente.
3. Valide regras Localiza-específicas via `scripts/validate.py --localiza`:
   - `domain` não vazio
   - Pelo menos 1 team member com role `Owner` (se team presente)
   - `schema[*].properties[*].description` presente em todas as colunas
   - `schema[*].dataGranularityDescription` presente em todos os objetos
   - `customProperties.contractCreatedTs` e `contractUpdatedTs` presentes
4. Se **atualização**, rode `scripts/version_bumper.py --old <old.yaml> --new <new.yaml>` para calcular o bump sugerido (MAJOR/MINOR/PATCH) e mostrar diff. Aplicar automaticamente após confirmação do usuário.
5. Mostre um resumo final (tabela com todas as seções) e peça confirmação.

### Passo 12 — Salvar

**Regra absoluta de path:** o contrato vai sempre para **`$(pwd)/data-contracts/<database_name>.<table_name>.odcs.yaml`**.

- `$(pwd)` é o diretório de trabalho atual do usuário **no momento da invocação** — a skill **não** sobe para a raiz de um projeto, **não** usa `docs/data-contracts/`, **não** tenta adivinhar um local "melhor". Se o usuário invocou a skill dentro de `~/projetos/meu-etl/`, o contrato vai para `~/projetos/meu-etl/data-contracts/`. Se invocou em `/tmp/`, vai para `/tmp/data-contracts/`. É literal.
- Se a pasta `data-contracts/` não existir, criar (`mkdir -p`).
- Se já existir um arquivo com o mesmo nome, trate como **modo atualização** (Passo 0) — não sobrescreva silenciosamente.

Ao invocar `scripts/generate.py`, sempre passar `--output-dir "$(pwd)"` explicitamente. Nunca use um caminho absoluto diferente, nem `docs/`, nem `~/data-contracts/`.

Se o usuário pediu **explicitamente** JSON: `scripts/generate.py --format json` e salva `.odcs.json` no mesmo lugar.

### Passo 13 — Orientar próximos passos

Sempre mostre no final:

```
✅ Contrato gerado: data-contracts/<db>.<table>.odcs.yaml

Próximos passos:
1. Revisar o contrato com o time/squad antes de commitar.
2. Se ainda não existe o projeto ETL, chame a skill `etl-scaffolding`
   — ela vai usar este contrato como input (mesmo database/table/layer).
3. Se já existe projeto, confira se `migrations/*.sql` bate com o schema
   deste contrato (o contrato é a fonte da verdade).
```

## Regras críticas — NÃO viole

1. **`apiVersion` é `v3.1.0` e `kind` é `DataContract`.** Nunca gere outra coisa.
2. **`id` é UUID v5 determinístico.** Mesmo dataset → mesmo id, sempre. O namespace usado é fixo (`scripts/id_generator.py`).
3. **Nunca omita `description` de colunas.** Na convenção Localiza, toda coluna tem descrição. Se usuário não souber, pergunte; não invente.
4. **Sempre exija `dataGranularityDescription` no objeto.** É obrigatório neste projeto mesmo sendo opcional no ODCS.
5. **`contractCreatedTs` nunca muda em atualização.** Só `contractUpdatedTs` é sobrescrito. Se o contrato antigo não tem `contractCreatedTs` (contratos pré-skill), mantenha a data de criação do arquivo original.
6. **Bump de versão segue semver estrito:**
   - MAJOR: remover coluna, mudar `logicalType` de coluna existente, mudar PK.
   - MINOR: adicionar coluna, adicionar server, adicionar regra de qualidade.
   - PATCH: mudar description, tags, customProperties, bumpar timestamps.
7. **Validação contra o schema oficial é bloqueante.** Não salve se falhar. Corrija ou peça ao usuário.
8. **Nomenclatura de camadas: `raw` / `context` / `semantic`.** Aceite entrada como `bronze/silver/gold` (medallion), mas sempre normalize antes de gravar.
9. **Tenant é opcional.** Nunca assuma `Localiza` silenciosamente. Pergunte, e se o usuário não souber, omita.
10. **Contrato é input, não output.** Se o usuário está rodando a skill dentro de um projeto ETL já gerado, **avise**: "normalmente o contrato vem antes; você está retrofitando. Isso é OK, mas na próxima vez considere gerar o contrato primeiro."
11. **Nunca registre o contrato em catálogo externo.** Só gere o arquivo. Registro é outra ferramenta.
12. **`team.name` é um único segmento da squad, nunca o path inteiro.** O `/` no squad é separador hierárquico. Pergunte ao usuário qual segmento (ex: `ll`, `ds`, `sp`, `hal`) representa a squad. **Nunca** grave `ll/ds/sp/hal` nem `ll-ds-sp-hal` em `team.name`.
13. **`businessOwner` e `technicalOwner` são obrigatórios em `team.customProperties`.** Nunca pule. Pergunte explicitamente ao usuário — são papéis distintos que respondem pelo significado (negócio) e pela execução (técnico) do dado.
14. **`domain` é sempre perguntado, nunca derivado silenciosamente do squad.** Sugira o último segmento como hipótese, mas confirme com o usuário. Domínio é uma decisão editorial (ex: `frota`, `vendas`), não necessariamente um segmento da squad.
15. **Contrato sempre em `$(pwd)/data-contracts/`.** `$(pwd)` é o diretório de trabalho atual do usuário, literal. Não suba para raiz de projeto, não use `docs/data-contracts/`, não use caminho absoluto diferente. A invocação é sempre `--output-dir "$(pwd)"`.
16. **Colunas de auditoria `dl_created_at`, `dl_updated_at`, `dl_applied_by` são sempre obrigatórias no schema.** Se o usuário não as informar (nem vierem do DDL), a skill as injeta automaticamente via `_ensure_audit_columns` no enrich (`timestamp`, `timestamp`, `string`, `required: true`, descrições canônicas). **Nunca** gere um contrato sem essas 3 colunas em cada objeto do schema — o lint Localiza reprova. Mencione ao usuário no resumo final quais colunas foram injetadas.

## Estrutura da skill

```
data-contracts-builder/
├── SKILL.md                    ← você está aqui
├── scripts/
│   ├── generate.py             ← orquestrador principal
│   ├── introspect_sql.py       ← parser DDL Iceberg (sqlglot)
│   ├── quality_suggester.py    ← heurísticas de DQ
│   ├── render.py               ← Jinja2 → YAML/JSON
│   ├── validate.py             ← JSON Schema + lint Localiza
│   ├── version_bumper.py       ← diff + semver
│   └── id_generator.py         ← UUID v5 determinístico
├── references/                 ← docs por seção ODCS (leia sob demanda)
│   ├── odcs-overview.md
│   ├── fundamentals.md
│   ├── schema.md
│   ├── references.md
│   ├── data-quality.md
│   ├── support.md
│   ├── pricing.md
│   ├── team.md
│   ├── roles.md
│   ├── sla.md
│   ├── infrastructure-servers.md
│   ├── custom-properties.md
│   ├── localiza-conventions.md ← defaults e regras locais
│   └── dq-heuristics.md        ← tabela de regras automáticas
├── assets/
│   ├── templates/
│   │   ├── full.yaml.j2        ← template principal
│   │   └── sections/           ← parciais por seção
│   ├── examples/
│   │   └── full-example.odcs.yaml
│   └── schemas/
│       └── odcs-v3.1.0.json    ← JSON Schema oficial
└── evals/
    └── evals.json              ← casos de teste
```

## Invocação dos scripts

```bash
# Criar contrato do zero (interactive — padrão)
python3 <skill-path>/scripts/generate.py \
    --answers <tmp-answers.json> \
    --output-dir "$(pwd)"          # contrato vai pra $(pwd)/data-contracts/

# Atualizar contrato existente
python3 <skill-path>/scripts/generate.py \
    --update-from <existing-contract.yaml> \
    --answers <tmp-answers.json> \
    --output-dir "$(pwd)"          # continua em $(pwd)/data-contracts/

# Modo batch (CI, retrofit, chamada programática)
# Valida answers.json contra assets/schemas/answers.schema.json ANTES do enrich.
# Em falha: exit 2 + erros estruturados em stderr. Nunca cai em interactive.
python3 <skill-path>/scripts/generate.py \
    --answers <answers.json> \
    --output-dir "$(pwd)" \
    --batch

# Só validar um YAML já escrito
python3 <skill-path>/scripts/validate.py <contract.yaml> --localiza

# Calcular diff entre duas versões
python3 <skill-path>/scripts/version_bumper.py \
    --old old.yaml --new new.yaml
```

O JSON de `--config` é o resultado do questionário (mesmos campos dos passos 1-10). Ver `references/localiza-conventions.md` para o schema completo de `answers.json`.

## Referências (leia sob demanda)

- `references/localiza-conventions.md` — defaults, tenant, domain, squad, camadas, path S3, engine DQ.
- `references/dq-heuristics.md` — tabela exata de regras sugeridas por nome/tipo.
- `references/fundamentals.md` — detalhes da seção Fundamentals do ODCS.
- `references/schema.md` — detalhes de objects, properties, logicalType/physicalType, arrays aninhados.
- `references/data-quality.md` — detalhes de library/sql/custom, Great Expectations, operadores.
- `references/support.md`, `references/team.md`, `references/sla.md` — seções obrigatórias.
- `references/infrastructure-servers.md` — tipos de servidor suportados (glue, athena, s3, etc.).
- `references/references.md`, `references/roles.md`, `references/pricing.md`, `references/custom-properties.md` — seções opcionais.

## Integração com outras skills

- **`etl-scaffolding`**: esta skill entrega o contrato; `etl-scaffolding` usa `database_name`, `table_name` e `customProperties.targetLayer` do contrato como input (`squad`, quando necessário, é perguntado novamente pelo scaffolding a partir do path S3 dos servers, já que não é persistido no contrato). Fluxo ideal:
  1. Usuário pede novo dataset → `data-contracts-builder` (aqui).
  2. Contrato salvo em `data-contracts/db.table.odcs.yaml`.
  3. Usuário pede scaffold → `etl-scaffolding` (lê o contrato, pergunta só runtime + engine).

Se outra skill quiser ler o contrato programaticamente, use `scripts/validate.py --load-only` que retorna o YAML parseado como JSON (útil pra evitar reimplementar o parser).
