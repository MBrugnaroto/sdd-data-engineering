"""Diff de dois contratos ODCS + sugestão de bump semver.

Regras (SKILL.md §6):
- MAJOR: remover coluna, mudar logicalType de coluna existente, mudar PK.
- MINOR: adicionar coluna, adicionar server, adicionar regra de qualidade.
- PATCH: mudar description, tags, customProperties, bumpar timestamps.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml


def _load(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(raw)
    return yaml.safe_load(raw)


def _bump(version: str, kind: str) -> str:
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Versão inválida (esperado X.Y.Z): {version}")
    major, minor, patch = (int(p) for p in parts)
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    if kind == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"Tipo de bump inválido: {kind}")


def _index_properties(schema_obj: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["name"]: p for p in (schema_obj.get("properties") or []) if p.get("name")}


def _index_schemas(contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {s["name"]: s for s in (contract.get("schema") or []) if s.get("name")}


def diff(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """Retorna dict com chaves major/minor/patch (listas de mudanças)."""
    changes = {"major": [], "minor": [], "patch": []}

    old_schemas = _index_schemas(old)
    new_schemas = _index_schemas(new)

    # Objetos removidos
    for name in old_schemas:
        if name not in new_schemas:
            changes["major"].append(f"Objeto removido: {name}")

    # Objetos adicionados
    for name in new_schemas:
        if name not in old_schemas:
            changes["minor"].append(f"Objeto adicionado: {name}")

    # Diff por objeto existente
    for name, new_obj in new_schemas.items():
        if name not in old_schemas:
            continue
        old_obj = old_schemas[name]
        old_props = _index_properties(old_obj)
        new_props = _index_properties(new_obj)

        for p in old_props:
            if p not in new_props:
                changes["major"].append(f"Coluna removida: {name}.{p}")

        for p, new_p in new_props.items():
            if p not in old_props:
                changes["minor"].append(f"Coluna adicionada: {name}.{p}")
                continue

            old_p = old_props[p]
            if old_p.get("logicalType") != new_p.get("logicalType"):
                changes["major"].append(
                    f"logicalType mudou em {name}.{p}: {old_p.get('logicalType')} → {new_p.get('logicalType')}"
                )
            if bool(old_p.get("primaryKey")) != bool(new_p.get("primaryKey")):
                changes["major"].append(f"primaryKey mudou em {name}.{p}")
            if old_p.get("physicalType") != new_p.get("physicalType"):
                changes["patch"].append(
                    f"physicalType mudou em {name}.{p}: {old_p.get('physicalType')} → {new_p.get('physicalType')}"
                )
            if old_p.get("description") != new_p.get("description"):
                changes["patch"].append(f"description mudou em {name}.{p}")
            if sorted(old_p.get("tags") or []) != sorted(new_p.get("tags") or []):
                changes["patch"].append(f"tags mudou em {name}.{p}")

    # Servers (minor se adicionou, major se removeu? Vamos tratar como minor/patch)
    old_servers = {s.get("server"): s for s in (old.get("servers") or []) if s.get("server")}
    new_servers = {s.get("server"): s for s in (new.get("servers") or []) if s.get("server")}
    for s in new_servers:
        if s not in old_servers:
            changes["minor"].append(f"Server adicionado: {s}")
    for s in old_servers:
        if s not in new_servers:
            changes["minor"].append(f"Server removido: {s}")

    # Data quality (só detecta adições/remoções a nível object)
    def _quality_ids(obj: dict[str, Any]) -> set[str]:
        ids = set()
        for q in (obj.get("quality") or []):
            if q.get("id"):
                ids.add(q["id"])
        for p in (obj.get("properties") or []):
            for q in (p.get("quality") or []):
                if q.get("id"):
                    ids.add(q["id"])
        return ids

    for name, new_obj in new_schemas.items():
        old_ids = _quality_ids(old_schemas.get(name, {}))
        new_ids = _quality_ids(new_obj)
        for q in new_ids - old_ids:
            changes["minor"].append(f"Regra de qualidade adicionada: {name}::{q}")
        for q in old_ids - new_ids:
            changes["minor"].append(f"Regra de qualidade removida: {name}::{q}")

    # Description / purpose / tags do contrato → patch
    old_desc = (old.get("description") or {})
    new_desc = (new.get("description") or {})
    for field in ("purpose", "limitations", "usage"):
        if old_desc.get(field) != new_desc.get(field):
            changes["patch"].append(f"description.{field} mudou")

    if sorted(old.get("tags") or []) != sorted(new.get("tags") or []):
        changes["patch"].append("tags do contrato mudaram")

    return changes


def suggested_bump(changes: dict[str, Any]) -> str:
    if changes["major"]:
        return "major"
    if changes["minor"]:
        return "minor"
    if changes["patch"]:
        return "patch"
    return "none"


def main() -> int:
    parser = argparse.ArgumentParser(description="Calcula diff semver entre duas versões do contrato")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--apply", action="store_true", help="Aplica o bump no campo version do --new e reescreve o arquivo")
    args = parser.parse_args()

    old = _load(Path(args.old))
    new = _load(Path(args.new))

    changes = diff(old, new)
    bump_kind = suggested_bump(changes)

    old_version = old.get("version", "0.0.0")
    new_version = _bump(old_version, bump_kind) if bump_kind != "none" else old_version

    result = {
        "old_version": old_version,
        "suggested_bump": bump_kind,
        "new_version": new_version,
        "changes": changes,
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))

    if args.apply and bump_kind != "none":
        new["version"] = new_version
        Path(args.new).write_text(
            yaml.safe_dump(new, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        print(f"\n✅ version atualizada em {args.new}: {old_version} → {new_version}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
