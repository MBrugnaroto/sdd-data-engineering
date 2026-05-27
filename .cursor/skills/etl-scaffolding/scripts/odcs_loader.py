"""Load and summarize ODCS v3.1.0 data contracts for scaffolding prefill.

Scans ``<cwd>/data-contracts/*.odcs.yaml`` (or a user-supplied directory),
parses each file, and returns a list of ``OdcsContract`` summaries that the
scaffolding skill can use to pre-populate answers (database_name, table_name,
layer, primary_key, schema preview) so the user only confirms rather than
re-typing information that the contract already encodes.

Usage (from SKILL.md Passo 2.5)::

    from odcs_loader import discover_contracts, contract_to_answers

    contracts = discover_contracts(Path.cwd())
    if contracts:
        # ask the user which one to use (single match => auto-offer)
        chosen = contracts[0]
        prefill = contract_to_answers(chosen)
        # prefill is merged into the answers dict before validate_config()

Standalone inspection::

    python3 odcs_loader.py [path-or-directory]

PyYAML is a hard dependency (see ``requirements.txt``). If it is missing the
module fails fast on import with a clear installation hint — no fallback
parser is provided (removed in 0.4.1).
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError as _exc:  # pragma: no cover - dependency missing
    raise ImportError(
        "PyYAML is required by etl-scaffolding/odcs_loader.py. "
        "Install it with `pip install -r .cursor/skills/etl-scaffolding/requirements.txt` "
        "(or `pip install 'PyYAML>=6.0'`)."
    ) from _exc


CONTRACTS_GLOB = "*.odcs.yaml"
DEFAULT_CONTRACTS_DIR = "data-contracts"

# ODCS customProperty that encodes the target data-lake layer.
LAYER_CUSTOM_PROPERTY = "targetLayer"
VALID_LAYERS = {"raw", "context", "semantic"}


@dataclass
class OdcsColumn:
    name: str
    physical_type: str | None
    logical_type: str | None
    required: bool = False
    primary_key: bool = False
    primary_key_position: int | None = None
    partitioned: bool = False


@dataclass
class OdcsContract:
    """Fields extracted from an ODCS file relevant to ETL scaffolding."""

    path: str
    contract_id: str | None
    contract_name: str | None
    version: str | None
    domain: str | None
    data_product: str | None
    database_name: str | None
    table_name: str | None
    physical_name: str | None
    layer: str | None
    squad: str | None
    primary_key: list[str] = field(default_factory=list)
    partition_keys: list[str] = field(default_factory=list)
    columns: list[OdcsColumn] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["columns"] = [asdict(c) for c in self.columns]
        return d


def _read_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _extract_layer(raw: dict[str, Any]) -> str | None:
    custom = raw.get("customProperties") or []
    for entry in custom:
        if not isinstance(entry, dict):
            continue
        if entry.get("property") == LAYER_CUSTOM_PROPERTY:
            val = str(entry.get("value", "")).strip().lower()
            return val or None
    return None


def _extract_database(raw: dict[str, Any]) -> str | None:
    servers = raw.get("servers") or []
    for srv in servers:
        if not isinstance(srv, dict):
            continue
        db = srv.get("database")
        if db:
            return str(db)
    # Fallback: first half of dataProduct (db.table)
    product = raw.get("dataProduct")
    if isinstance(product, str) and "." in product:
        return product.split(".", 1)[0]
    return None


def _extract_squad(raw: dict[str, Any]) -> str | None:
    team = raw.get("team")
    if isinstance(team, dict):
        name = team.get("name")
        if name:
            return str(name)
    return None


def _extract_schema(raw: dict[str, Any]) -> tuple[str | None, str | None, list[OdcsColumn], list[str], list[str]]:
    """Return (table_name, physical_name, columns, primary_key, partition_keys)."""
    schema = raw.get("schema") or []
    if not schema:
        return None, None, [], [], []
    first = schema[0] if isinstance(schema[0], dict) else {}
    table_name = first.get("name")
    physical_name = first.get("physicalName") or table_name

    columns: list[OdcsColumn] = []
    pk_with_pos: list[tuple[int, str]] = []
    partitions: list[str] = []

    for prop in first.get("properties") or []:
        if not isinstance(prop, dict):
            continue
        name = prop.get("name")
        if not name:
            continue
        col = OdcsColumn(
            name=str(name),
            physical_type=prop.get("physicalType"),
            logical_type=prop.get("logicalType"),
            required=bool(prop.get("required", False)),
            primary_key=bool(prop.get("primaryKey", False)),
            primary_key_position=prop.get("primaryKeyPosition"),
            partitioned=bool(prop.get("partitioned", False)),
        )
        columns.append(col)
        if col.primary_key:
            pos = col.primary_key_position if col.primary_key_position is not None else 999
            pk_with_pos.append((pos, col.name))
        if col.partitioned:
            partitions.append(col.name)

    primary_key = [name for _, name in sorted(pk_with_pos)]
    return str(table_name) if table_name else None, str(physical_name) if physical_name else None, columns, primary_key, partitions


def load_contract(path: Path) -> OdcsContract:
    raw = _read_yaml(path)
    layer = _extract_layer(raw)
    if layer and layer not in VALID_LAYERS:
        layer = None  # ignore invalid; scaffolding will prompt for it
    table_name, physical_name, columns, primary_key, partition_keys = _extract_schema(raw)
    return OdcsContract(
        path=str(path),
        contract_id=raw.get("id"),
        contract_name=raw.get("name"),
        version=raw.get("version"),
        domain=raw.get("domain"),
        data_product=raw.get("dataProduct"),
        database_name=_extract_database(raw),
        table_name=table_name,
        physical_name=physical_name,
        layer=layer,
        squad=_extract_squad(raw),
        primary_key=primary_key,
        partition_keys=partition_keys,
        columns=columns,
    )


def discover_contracts(root: Path, subdir: str = DEFAULT_CONTRACTS_DIR) -> list[OdcsContract]:
    """Find and parse every ``*.odcs.yaml`` file under ``<root>/<subdir>/``.

    Returns an empty list if the directory doesn't exist. Never raises on
    parse errors of individual files — bad files are silently skipped so the
    skill can still run in interactive mode.
    """
    target = (root / subdir).resolve() if not Path(subdir).is_absolute() else Path(subdir)
    if not target.is_dir():
        return []
    contracts: list[OdcsContract] = []
    for candidate in sorted(target.glob(CONTRACTS_GLOB)):
        try:
            contracts.append(load_contract(candidate))
        except Exception as exc:  # pragma: no cover - defensive
            print(f"[odcs_loader] skip {candidate}: {exc}", file=sys.stderr)
    return contracts


def contract_to_answers(contract: OdcsContract) -> dict[str, Any]:
    """Derive a partial scaffolding answers dict from an ODCS contract.

    Only fields that the contract unambiguously encodes are returned.  The
    skill must still collect missing fields (runtime, engine, project_name,
    include_schema_evolution, etc.) interactively before calling the
    generator.
    """
    answers: dict[str, Any] = {}
    if contract.database_name:
        answers["database_name"] = contract.database_name
    if contract.physical_name or contract.table_name:
        answers["table_name"] = contract.physical_name or contract.table_name
    if contract.layer:
        answers["layer"] = contract.layer
    if contract.squad:
        answers["squad"] = contract.squad
    return answers


def summarize(contract: OdcsContract) -> str:
    """Return a short, human-readable summary to show the user in Passo 2.5."""
    cols = ", ".join(c.name for c in contract.columns[:6])
    if len(contract.columns) > 6:
        cols += f", ... (+{len(contract.columns) - 6})"
    pk = ", ".join(contract.primary_key) or "-"
    parts = [
        f"contract : {contract.contract_name or '?'} v{contract.version or '?'}",
        f"path     : {contract.path}",
        f"database : {contract.database_name or '?'}",
        f"table    : {contract.table_name or '?'}",
        f"layer    : {contract.layer or '?'}",
        f"squad    : {contract.squad or '?'}",
        f"pk       : {pk}",
        f"columns  : {cols or '(none)'}",
    ]
    return "\n".join(parts)


def _cli(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path.cwd()
    if root.is_file():
        contracts = [load_contract(root)]
    else:
        contracts = discover_contracts(root)
    if not contracts:
        print(f"[odcs_loader] no ODCS contracts found under {root}")
        return 0
    for c in contracts:
        print(summarize(c))
        print("-" * 60)
    print(json.dumps([c.to_dict() for c in contracts], indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(_cli(sys.argv))
