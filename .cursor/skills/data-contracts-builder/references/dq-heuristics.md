# Heurísticas de Data Quality

Tabela de regras que `scripts/quality_suggester.py` gera automaticamente com base no **nome** e **tipo** da coluna. Todas usam `type: library` (portável, sem SQL nem engine externa).

## Regras por property (coluna)

| Condição de ativação | Regras geradas |
|---|---|
| Coluna tem `primaryKey=true`, ou nome termina em `_id`, `_pk`, ou é literalmente `id`/`pk` | `nullValues mustBe 0` + `duplicateValues mustBe 0` |
| Coluna é de auditoria: `dl_created_at`, `dl_updated_at`, `dl_applied_by`, `created_at`, `updated_at` | `nullValues mustBe 0` |
| Nome contém `email` (case-insensitive) | `invalidValues mustBe 0` com `pattern: ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$` |
| Nome ∈ `{cpf, nr_cpf, num_cpf, cpf_cliente}` | `invalidValues mustBe 0` com `pattern: ^\d{11}$|^\d{3}\.\d{3}\.\d{3}-\d{2}$` |
| Nome ∈ `{cnpj, nr_cnpj, num_cnpj, cnpj_cliente}` | `invalidValues mustBe 0` com `pattern: ^\d{14}$|^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$` |

## Regras por schema (objeto/tabela)

| Condição | Regra |
|---|---|
| Sempre (modo `sim` ou `minimo`) | `rowCount mustBeGreaterThan 0` |
| PK composta (>1 coluna com `primaryKey=true`), modo `sim` apenas | `duplicateValues mustBe 0` com `arguments.properties: [<pk1>, <pk2>, ...]` |

## Modos

- `sim` (default): todas as regras acima.
- `minimo`: só `rowCount > 0` no schema-level; nenhuma regra por coluna.
- `nao`: nenhuma regra gerada.

## Dimensões usadas

Mapeamento pra `quality.dimension` (ver `data-quality.md`):

| Heurística | Dimension |
|---|---|
| `nullValues`, `rowCount` | `completeness` |
| `duplicateValues` (PK/unique) | `uniqueness` |
| `invalidValues` (pattern) | `conformity` |

## Exemplo de saída

Para a coluna `vehicle_id` marcada como PK:

```yaml
quality:
  - id: vehicle_id_no_nulls
    metric: nullValues
    mustBe: 0
    unit: rows
    description: A coluna vehicle_id não deve conter valores nulos.
    dimension: completeness
  - id: vehicle_id_unique
    metric: duplicateValues
    mustBe: 0
    unit: rows
    description: A coluna vehicle_id é identificadora e não deve ter duplicatas.
    dimension: uniqueness
```

## O que **não** é sugerido (deixar para o usuário)

- Regras de range (`mustBeBetween`) — precisa contexto de negócio.
- Regras SQL customizadas (`type: sql`) — dependem do server/dialect.
- Regras Great Expectations (`type: custom engine: greatExpectations`) — deixar o usuário colar o bloco pronto se tiver.
- `missingValues` com listas customizadas — precisa saber o que é "missing" no domínio.
