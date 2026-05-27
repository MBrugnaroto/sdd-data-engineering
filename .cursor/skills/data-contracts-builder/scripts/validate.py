"""Validação de contratos ODCS v3.1.0.

Duas camadas:
1. Schema oficial (JSON Schema) — bundled em assets/schemas/odcs-v3.1.0.json.
2. Lint Localiza — regras locais (ver references/localiza-conventions.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
import yaml


SCHEMA_PATH = Path(__file__).resolve().parent.parent / "assets" / "schemas" / "odcs-v3.1.0.json"

# Colunas de auditoria obrigatórias na convenção Localiza M7-DS.
# Toda tabela do data lake precisa delas — o enrich do generate.py as injeta
# automaticamente quando o usuário/DDL não as informa; este lint serve de
# segunda camada para flagrar contratos editados à mão que as tenham
# removido acidentalmente.
REQUIRED_AUDIT_COLUMNS: tuple[str, ...] = (
    "dl_created_at",
    "dl_updated_at",
    "dl_applied_by",
)


def load_contract(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(raw)
    return yaml.safe_load(raw)


def validate_against_schema(contract: dict[str, Any]) -> list[str]:
    """Retorna lista de erros (vazia = válido)."""
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)

    validator = jsonschema.Draft201909Validator(schema)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(contract), key=lambda e: list(e.absolute_path)):
        path = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"[{path}] {err.message}")
    return errors


# ---------- Lint Localiza ----------


def lint_localiza(contract: dict[str, Any]) -> list[str]:
    """Regras locais do M7-DS, além do ODCS padrão.

    Ver SKILL.md passo 11 e references/localiza-conventions.md.
    """
    errors: list[str] = []

    # Fundamentals
    if contract.get("apiVersion") != "v3.1.0":
        errors.append("apiVersion deve ser exatamente 'v3.1.0'")
    if contract.get("kind") != "DataContract":
        errors.append("kind deve ser 'DataContract'")
    if not contract.get("domain"):
        errors.append("domain é obrigatório (convenção Localiza)")
    if not contract.get("dataProduct"):
        errors.append("dataProduct é obrigatório (convenção Localiza)")
    desc = contract.get("description") or {}
    if not desc.get("purpose"):
        errors.append("description.purpose é obrigatório (convenção Localiza)")

    # Schema
    schemas = contract.get("schema") or []
    if not schemas:
        errors.append("schema deve conter pelo menos 1 objeto")
    for i, obj in enumerate(schemas):
        obj_label = obj.get("name", f"schema[{i}]")
        for field in ("id", "name", "logicalType", "physicalType", "description"):
            if not obj.get(field):
                errors.append(f"schema[{obj_label}].{field} é obrigatório (convenção Localiza)")
        if not obj.get("dataGranularityDescription"):
            errors.append(
                f"schema[{obj_label}].dataGranularityDescription é obrigatório (convenção Localiza)"
            )
        props = obj.get("properties") or []
        if not props:
            errors.append(f"schema[{obj_label}].properties deve conter pelo menos 1 coluna")
        for p in props:
            p_label = p.get("name", "<unnamed>")
            for field in ("id", "name", "logicalType", "physicalType", "description"):
                if not p.get(field):
                    errors.append(
                        f"schema[{obj_label}].properties[{p_label}].{field} é obrigatório (convenção Localiza)"
                    )

        # Colunas de auditoria: toda tabela do data lake M7-DS precisa das 3.
        # O enrich do generate.py já as injeta quando ausentes — se chegaram
        # aqui sem elas, ou o contrato foi editado à mão ou veio de fora
        # do fluxo normal da skill. Em qualquer caso, o lint deve reprovar.
        prop_names = {
            str(p.get("name")).lower()
            for p in props
            if isinstance(p, dict) and p.get("name")
        }
        for audit_col in REQUIRED_AUDIT_COLUMNS:
            if audit_col not in prop_names:
                errors.append(
                    f"schema[{obj_label}].properties: coluna de auditoria "
                    f"'{audit_col}' é obrigatória (convenção Localiza M7-DS — "
                    f"toda tabela do data lake tem dl_created_at, dl_updated_at, "
                    f"dl_applied_by)."
                )

    # Support
    support = contract.get("support") or []
    if not support:
        errors.append("support deve conter pelo menos 1 canal (convenção Localiza)")
    for i, s in enumerate(support):
        for field in ("channel", "description", "tool"):
            if not s.get(field):
                errors.append(f"support[{i}].{field} é obrigatório (convenção Localiza)")

    # Team
    team = contract.get("team")
    if not team:
        errors.append("team é obrigatório (convenção Localiza)")
    else:
        t_name = team.get("name")
        if not t_name:
            errors.append("team.name é obrigatório (convenção Localiza)")
        else:
            t_name_str = str(t_name).strip()
            # '/' é separador do squad path — team.name deve ser 1 segmento.
            if "/" in t_name_str:
                errors.append(
                    f"team.name='{t_name_str}' não pode conter '/'. Use apenas "
                    f"um segmento do squad (ex: 'hal', 'ds', 'll')."
                )
            else:
                # Se parece uma concatenação do squad com outro separador
                # (hífen, ponto, underscore), avisar — provavelmente é o
                # bug do path inteiro sendo jogado aqui com outro separador.
                # Heurística: nomes com múltiplos separadores típicos são
                # muito provavelmente o squad-path inteiro reescrito.
                for sep in ("-", ".", "_"):
                    if sep in t_name_str:
                        parts = [p for p in t_name_str.split(sep) if p]
                        if len(parts) >= 3 and all(
                            1 <= len(p) <= 4 for p in parts
                        ):
                            errors.append(
                                f"team.name='{t_name_str}' parece ser um "
                                f"squad path inteiro concatenado com '{sep}'. "
                                f"Use apenas um segmento (ex: '{parts[-1]}' ou "
                                f"'{parts[0]}')."
                            )
                            break
        if not team.get("description"):
            errors.append("team.description é obrigatório (convenção Localiza)")

        # businessOwner e technicalOwner em team.customProperties
        team_custom = {
            c.get("property"): c.get("value")
            for c in (team.get("customProperties") or [])
            if c.get("property")
        }
        for required_role in ("businessOwner", "technicalOwner"):
            if not team_custom.get(required_role):
                errors.append(
                    f"team.customProperties deve conter '{required_role}' "
                    f"com value='Nome <email>' (convenção Localiza — "
                    f"responsável de negócio e técnico são obrigatórios)."
                )

    # SLA
    sla = contract.get("slaProperties") or []
    if not sla:
        errors.append("slaProperties deve conter pelo menos 1 item (convenção Localiza)")

    # Custom
    custom = contract.get("customProperties") or []
    props_present = {c.get("property") for c in custom}
    for required in ("contractCreatedTs", "contractUpdatedTs"):
        if required not in props_present:
            errors.append(
                f"customProperties deve conter '{required}' (convenção Localiza)"
            )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida contrato ODCS")
    parser.add_argument("contract", help="Caminho do .yaml/.json do contrato")
    parser.add_argument("--localiza", action="store_true", help="Aplica lint Localiza além do schema")
    parser.add_argument("--load-only", action="store_true", help="Parseia e imprime como JSON (sem validar)")
    args = parser.parse_args()

    path = Path(args.contract)
    if not path.exists():
        print(f"Arquivo não encontrado: {path}", file=sys.stderr)
        return 1

    contract = load_contract(path)

    if args.load_only:
        print(json.dumps(contract, indent=2, ensure_ascii=False, default=str))
        return 0

    schema_errors = validate_against_schema(contract)
    localiza_errors = lint_localiza(contract) if args.localiza else []

    if schema_errors:
        print("❌ Erros de schema ODCS:", file=sys.stderr)
        for e in schema_errors:
            print(f"  - {e}", file=sys.stderr)

    if localiza_errors:
        print("❌ Erros de lint Localiza:", file=sys.stderr)
        for e in localiza_errors:
            print(f"  - {e}", file=sys.stderr)

    if schema_errors or localiza_errors:
        return 2

    print(f"✅ Contrato válido: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
