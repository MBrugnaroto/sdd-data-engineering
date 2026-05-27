# Convenções Localiza (M7-DS) — específicas da skill

Este arquivo cobre apenas o que **a skill** faz além do que está nos KBs. Padrões declarativos (nomenclatura, domínios, squad, bucket) vivem no KB `platform-patterns/`; estrutura ODCS e lifecycle vivem no KB `data-contracts/`.

## 1. Fontes da verdade (KB)

| Tópico | Fonte |
|---|---|
| Nomenclatura `m7_dl_{layer}_{domain}`, `hml`/`prod`, email `@localiza.com` | [.cursor/kb/platform-patterns/concepts/env-and-naming.md](../../../kb/platform-patterns/concepts/env-and-naming.md) |
| Camadas `raw`/`context`/`semantic` (+ mapa bronze/silver/gold) | [.cursor/kb/platform-patterns/concepts/layer-naming.md](../../../kb/platform-patterns/concepts/layer-naming.md) |
| Códigos de domínio (`ll`/`ds`/`sp`/`hal`/`cs`/`op`/`sc`/`it`; lista aberta) | [.cursor/kb/platform-patterns/concepts/domain-codes.md](../../../kb/platform-patterns/concepts/domain-codes.md) |
| Squad path, `team.name` de 1 segmento, ownership | [.cursor/kb/platform-patterns/patterns/squad-and-ownership.md](../../../kb/platform-patterns/patterns/squad-and-ownership.md) |
| Bucket S3 (`m7-us-east-1-{layer}{-hml\|""}`), paths de deploy | [.cursor/kb/platform-patterns/patterns/bucket-and-path-conventions.md](../../../kb/platform-patterns/patterns/bucket-and-path-conventions.md) |
| Estrutura ODCS v3.1.0 (12 seções, campos obrigatórios) | [.cursor/kb/data-contracts/quick-reference.md](../../../kb/data-contracts/quick-reference.md) |
| Lifecycle `draft → active → deprecated → retired` | [.cursor/kb/data-contracts/concepts/contract-lifecycle.md](../../../kb/data-contracts/concepts/contract-lifecycle.md) |
| Semver bump rules | [.cursor/kb/data-contracts/patterns/versioning-semver.md](../../../kb/data-contracts/patterns/versioning-semver.md) |
| Checklist de authoring (Localiza lint) | [.cursor/kb/data-contracts/patterns/authoring-checklist.md](../../../kb/data-contracts/patterns/authoring-checklist.md) |

## 2. Derivações específicas da skill (procedural, não vivem no KB)

- **UUID namespace determinístico** — `id` = UUID v5 de `{tenant\|"_"}/{domain}/{dataProduct}/{name}` com namespace fixo em [scripts/id_generator.py](../scripts/id_generator.py). Garante idempotência entre reruns.
- **DDL introspection** — quando o usuário cola um `CREATE TABLE <db>.<table>`, a skill extrai `database_name`/`table_name` da DDL como-está (mesmo que fuja de `m7_dl_{layer}_{domain}`); só **avisa** se fugir do padrão, nunca força rename.
- **Sugestão de `database_name`** — se o usuário não informou nome nem DDL, sugere `m7_dl_{layer}_{domain}` baseado nas respostas de layer/domain; o nome real é sempre confirmado.
- **`team.name` disambiguation** — o squad vem em path (`ll/ds/sp/hal`); a skill oferece cada segmento como opção via `AskQuestion` + "outro". **Nunca** grava path completo com `/` no `team.name`.
- **`domain` nunca derivado silenciosamente** — sempre perguntado via `AskQuestion`, oferecendo a lista base do KB `domain-codes.md` + "outro". É decisão editorial do usuário, não inferência.
- **`enrich_answers` move owners** — `team.businessOwner` / `team.technicalOwner` do `answers.json` são movidos para `team.customProperties` como `property: businessOwner` / `property: technicalOwner`. Validação falha se qualquer um estiver ausente.
- **Composição de `server.location` S3** — `s3://m7-us-east-1-{layer}{env_suffix}/{squad}/{table_name_kebab}`, onde `{env_suffix}` é `-hml` em hml e vazio em prod. Padrão de bucket vem do KB; a skill apenas compõe a string.

## 3. Defaults obrigatórios locais (injetados por `enrich_answers`)

Estes três `customProperties` são **obrigatórios** em todo contrato Localiza e injetados automaticamente quando ausentes do `answers.json`:

```yaml
customProperties:
  - property: contractCreatedTs
    value: "<ISO8601 UTC>"              # imutável após criação
  - property: contractUpdatedTs
    value: "<ISO8601 UTC>"              # atualizado em todo bump de versão
  - property: targetLayer
    value: <raw|context|semantic>       # camada alvo no Data Lake
```

Regras:

- `contractCreatedTs` **nunca** muda em update — só `contractUpdatedTs`.
- `targetLayer` deve coincidir com `layer` no `answers.json` (validação cruzada).
- `squad` **não** entra em `customProperties` — vive em `team.members[].roles` ou em documentação do squad; ver [.cursor/kb/platform-patterns/patterns/squad-and-ownership.md](../../../kb/platform-patterns/patterns/squad-and-ownership.md).

## Support default

A skill sempre injeta o canal base `data-contract-support` (teams) quando `support` está vazio. O usuário pode adicionar outros canais; remover o default requer opt-out explícito.

## Engine de Data Quality

Default: `engine: greatExpectations` quando a regra é `type: custom`. Para regras simples, prefira `type: library` (portável, sem engine). Ver [.cursor/kb/data-contracts/concepts/quality-section.md](../../../kb/data-contracts/concepts/quality-section.md).
