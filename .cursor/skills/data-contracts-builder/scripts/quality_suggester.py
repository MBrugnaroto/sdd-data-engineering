"""Heurísticas de Data Quality para ODCS v3.1.0.

Recebe a lista de colunas (já introspectadas) e produz uma lista de regras
sugeridas, seguindo o formato library/sql/custom do ODCS. Ver também
references/dq-heuristics.md.

As regras são apenas sugestões — o usuário pode aceitar/rejeitar cada uma.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any


EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
CPF_PATTERN = r"^\d{11}$|^\d{3}\.\d{3}\.\d{3}-\d{2}$"
CNPJ_PATTERN = r"^\d{14}$|^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$"


def _is_id_or_pk(col_name: str, is_pk: bool) -> bool:
    if is_pk:
        return True
    return bool(re.search(r"(^|_)id$|(^|_)pk$", col_name, re.IGNORECASE))


def _is_audit_col(col_name: str) -> bool:
    return col_name.lower() in {
        "dl_created_at",
        "dl_updated_at",
        "dl_applied_by",
        "created_at",
        "updated_at",
    }


def _is_email(col_name: str) -> bool:
    return "email" in col_name.lower()


def _is_cpf(col_name: str) -> bool:
    return col_name.lower() in {"cpf", "nr_cpf", "num_cpf", "cpf_cliente"}


def _is_cnpj(col_name: str) -> bool:
    return col_name.lower() in {"cnpj", "nr_cnpj", "num_cnpj", "cnpj_cliente"}


def suggest_property_rules(column: dict[str, Any]) -> list[dict[str, Any]]:
    """Sugere regras de qualidade para uma única coluna.

    Column dict esperado (compatível com output de introspect_sql):
      - name: str
      - logical_type: str (opcional)
      - primary_key: bool (opcional, default False)
      - partitioned: bool (opcional, default False)
    """
    rules: list[dict[str, Any]] = []
    name = column["name"]
    is_pk = bool(column.get("primary_key", False))

    if _is_id_or_pk(name, is_pk):
        rules.append(
            {
                "id": f"{name}_no_nulls",
                "metric": "nullValues",
                "mustBe": 0,
                "unit": "rows",
                "description": f"A coluna {name} não deve conter valores nulos.",
                "dimension": "completeness",
            }
        )
        rules.append(
            {
                "id": f"{name}_unique",
                "metric": "duplicateValues",
                "mustBe": 0,
                "unit": "rows",
                "description": f"A coluna {name} é identificadora e não deve ter duplicatas.",
                "dimension": "uniqueness",
            }
        )
        return rules

    if _is_audit_col(name):
        rules.append(
            {
                "id": f"{name}_no_nulls",
                "metric": "nullValues",
                "mustBe": 0,
                "unit": "rows",
                "description": f"A coluna de auditoria {name} deve sempre estar preenchida.",
                "dimension": "completeness",
            }
        )
        return rules

    if _is_email(name):
        rules.append(
            {
                "id": f"{name}_valid_format",
                "metric": "invalidValues",
                "mustBe": 0,
                "unit": "rows",
                "arguments": {"pattern": EMAIL_PATTERN},
                "description": f"A coluna {name} deve conter e-mails válidos.",
                "dimension": "conformity",
            }
        )
        return rules

    if _is_cpf(name):
        rules.append(
            {
                "id": f"{name}_valid_format",
                "metric": "invalidValues",
                "mustBe": 0,
                "unit": "rows",
                "arguments": {"pattern": CPF_PATTERN},
                "description": f"A coluna {name} deve conter CPFs válidos (com ou sem máscara).",
                "dimension": "conformity",
            }
        )
        return rules

    if _is_cnpj(name):
        rules.append(
            {
                "id": f"{name}_valid_format",
                "metric": "invalidValues",
                "mustBe": 0,
                "unit": "rows",
                "arguments": {"pattern": CNPJ_PATTERN},
                "description": f"A coluna {name} deve conter CNPJs válidos (com ou sem máscara).",
                "dimension": "conformity",
            }
        )
        return rules

    return rules


def suggest_schema_rules(
    columns: list[dict[str, Any]],
    object_name: str,
    minimal: bool = False,
) -> list[dict[str, Any]]:
    """Sugere regras a nível de objeto (schema-level)."""
    rules: list[dict[str, Any]] = [
        {
            "id": f"{object_name}_not_empty",
            "metric": "rowCount",
            "mustBeGreaterThan": 0,
            "unit": "rows",
            "description": f"A tabela {object_name} deve conter ao menos uma linha.",
            "dimension": "completeness",
        }
    ]

    if minimal:
        return rules

    pk_cols = [c["name"] for c in columns if c.get("primary_key")]
    if len(pk_cols) > 1:
        rules.append(
            {
                "id": f"{object_name}_unique_composite_pk",
                "metric": "duplicateValues",
                "mustBe": 0,
                "unit": "rows",
                "arguments": {"properties": pk_cols},
                "description": f"A combinação {', '.join(pk_cols)} deve ser única.",
                "dimension": "uniqueness",
            }
        )

    return rules


def suggest_all(
    columns: list[dict[str, Any]],
    object_name: str,
    mode: str = "sim",
) -> dict[str, Any]:
    """Retorna dict no formato esperado pelo renderer.

    mode:
      - "sim": todas as heurísticas (property-level + schema-level)
      - "minimo": só rowCount > 0
      - "nao": lista vazia
    """
    if mode == "nao":
        return {"object_quality": [], "property_quality": {}}

    schema_rules = suggest_schema_rules(columns, object_name, minimal=(mode == "minimo"))

    property_rules: dict[str, list[dict[str, Any]]] = {}
    if mode == "sim":
        for col in columns:
            col_rules = suggest_property_rules(col)
            if col_rules:
                property_rules[col["name"]] = col_rules

    return {"object_quality": schema_rules, "property_quality": property_rules}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sugere regras de DQ a partir de colunas")
    parser.add_argument("--columns-json", required=True, help="Arquivo JSON com lista de colunas")
    parser.add_argument("--object-name", required=True)
    parser.add_argument("--mode", choices=["sim", "minimo", "nao"], default="sim")
    args = parser.parse_args()

    with open(args.columns_json, encoding="utf-8") as f:
        columns = json.load(f)

    result = suggest_all(columns, args.object_name, args.mode)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
