"""CLI: verify Iceberg table in Glue — PyIceberg load_table, datacontract test (Athena), Athena SELECT smoke.

Runs three checks in order (premissas P2 metadata inspection, P4 contract test, P3 cross-engine read):

1. **load_table** — ``GlueCatalog.load_table`` and print Iceberg metadata summary (format version,
   table properties, metadata location).
2. **datacontract test** — programmatic ``DataContract(...).test()`` against the Athena server entry
   in the contract (same engine as ``datacontract test`` CLI; avoids ``python -m datacontract.cli``
   registering commands on a duplicate ``app`` instance).
3. **Athena smoke** — ``boto3.client("athena").start_query_execution`` with
   ``SELECT * FROM <db>.<table> LIMIT 1``, poll until ``SUCCEEDED`` or ``FAILED``.

Environment (same as ``apply_create.py`` for Glue):

  AWS_PROFILE, AWS_REGION  — optional; passed to PyIceberg Glue catalog properties.
  POC_GLUE_DATABASE, POC_S3_BASE — optional overrides for resolved namespace / location intent.

Athena / results:

  POC_ATHENA_WORKGROUP  — optional; if unset, Athena uses the account default workgroup.
  POC_ATHENA_POLL_SEC   — optional; max seconds to wait for query (default: 120).

Example::

    cd .cursor/tmp/poc-odcs-ddl
    export AWS_PROFILE=my-dev AWS_REGION=us-east-1
    export POC_GLUE_DATABASE=m7_dl_context_poc
    python src/verify.py --contract contracts/poc_table.v1.odcs.yaml --results-dir results

Post–ALTER (contract v2 + full metadata snapshot for ``results/metadata-after-alter.json``)::

    python src/verify.py --contract contracts/poc_table.v2.odcs.yaml --results-dir results \\
      --metadata-snapshot-out results/metadata-after-alter.json

If ``metadata-after-alter.json`` already exists (e.g. written by ``apply_alter.py``), its
``applied_add_columns`` field is preserved when overwriting with the verify snapshot.

"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Mapping

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import boto3
from apply_create import (
    _apply_poc_env_overrides,
    _default_contract_path,
    _glue_catalog_properties,
)
from metadata_snapshot import (
    collect_iceberg_metadata_snapshot,
    validate_format_version_and_tblproperties,
)
from odcs_loader import (
    OdcsLoaderError,
    OdcsValidationError,
    extract_iceberg_physical_spec_from_contract,
    load_and_validate,
)
from odcs_to_pyiceberg import render
from pyiceberg.catalog.glue import GlueCatalog
from pyiceberg.exceptions import NoSuchTableError

# Optional: datacontract-cli (declared in requirements.txt)
try:
    from datacontract.data_contract import DataContract
except ImportError:  # pragma: no cover - runtime env without datacontract-cli
    DataContract = None  # type: ignore[misc, assignment]


def _first_athena_server(contract: Mapping[str, Any]) -> Mapping[str, Any] | None:
    for server in contract.get("servers") or []:
        if not isinstance(server, Mapping):
            continue
        if str(server.get("type") or "").lower() != "athena":
            continue
        return server
    return None


def _athena_boto_kwargs(server: Mapping[str, Any]) -> dict[str, str]:
    region = (os.environ.get("AWS_REGION") or server.get("regionName") or "").strip()
    out: dict[str, str] = {}
    if region:
        out["region_name"] = region
    return out


def _load_table_summary(table: Any) -> dict[str, Any]:
    """Minimal JSON-serializable snapshot for P2 / results."""
    meta = table.metadata
    props = dict(meta.properties) if getattr(meta, "properties", None) else {}
    return {
        "metadata_location": getattr(table, "metadata_location", None),
        "format_version": getattr(meta, "format_version", None),
        "table_uuid": str(meta.table_uuid) if getattr(meta, "table_uuid", None) is not None else None,
        "properties": props,
    }


def _run_datacontract_test(contract_path: Path, server_id: str | None) -> tuple[int, str]:
    """Return (exit_code, human-readable summary). server_id None => all servers."""
    if DataContract is None:
        return (
            2,
            "datacontract-cli is not installed (cannot import datacontract.data_contract.DataContract).",
        )
    loc = str(contract_path.resolve())
    server = server_id if server_id and server_id != "all" else None
    run = DataContract(data_contract_file=loc, server=server, schema_name="all").test()
    lines: list[str] = [f"datacontract test result: {run.result}"]
    for chk in run.checks or []:
        lines.append(
            f"  - [{chk.result}] {chk.type}: {chk.name or ''} "
            f"{('— ' + chk.reason) if chk.reason else ''}".rstrip()
        )
    if run.logs:
        lines.append("logs (tail):")
        for log in (run.logs or [])[-12:]:
            lines.append(f"  [{log.level}] {log.message}")
    text = "\n".join(lines)
    return (0 if run.has_passed() else 1, text)


def _athena_smoke(
    *,
    database: str,
    table: str,
    catalog: str,
    output_location: str,
    boto_kwargs: dict[str, str],
    workgroup: str | None,
    poll_sec: float,
) -> tuple[int, str]:
    client = boto3.client("athena", **boto_kwargs)
    # Simple identifiers: POC table/database names are alphanumeric + underscore.
    sql = f"SELECT * FROM {database}.{table} LIMIT 1"
    params: dict[str, Any] = {
        "QueryString": sql,
        "QueryExecutionContext": {"Database": database, "Catalog": catalog},
        "ResultConfiguration": {"OutputLocation": output_location.rstrip("/") + "/"},
    }
    if workgroup:
        params["WorkGroup"] = workgroup
    try:
        resp = client.start_query_execution(**params)
    except Exception as e:
        return (1, f"Athena start_query_execution failed: {e}")
    qid = resp["QueryExecutionId"]
    deadline = time.monotonic() + poll_sec
    state = "RUNNING"
    reason = ""
    while time.monotonic() < deadline:
        detail = client.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        status = detail["Status"]
        state = status["State"]
        reason = status.get("StateChangeReason") or ""
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(0.7)
    lines = [
        f"Athena query_id: {qid}",
        f"SQL: {sql}",
        f"final_state: {state}",
    ]
    if reason:
        lines.append(f"state_change_reason: {reason}")
    if state != "SUCCEEDED":
        return (1, "\n".join(lines))
    return (0, "\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Glue Iceberg table: PyIceberg load_table + datacontract test + Athena SELECT.",
    )
    parser.add_argument(
        "--contract",
        type=Path,
        default=_default_contract_path(),
        help="Path to ODCS YAML (default: contracts/poc_table.v1.odcs.yaml).",
    )
    parser.add_argument(
        "--schema-index",
        type=int,
        default=0,
        help="Index of the table object in contract['schema'] (default: 0).",
    )
    parser.add_argument(
        "--catalog-name",
        default=os.environ.get("POC_GLUE_CATALOG_NAME", "").strip() or "glue",
        help="GlueCatalog name (default: glue, or POC_GLUE_CATALOG_NAME).",
    )
    parser.add_argument(
        "--datacontract-server",
        default=os.environ.get("POC_DATACONTRACT_SERVER_ID", "").strip(),
        help="Server ``id`` from the contract for datacontract test (default: first type=athena, "
        "or env POC_DATACONTRACT_SERVER_ID). Use 'all' to test all servers.",
    )
    parser.add_argument(
        "--skip-datacontract",
        action="store_true",
        help="Skip datacontract test (e.g. offline or CLI-only debugging).",
    )
    parser.add_argument(
        "--skip-athena",
        action="store_true",
        help="Skip Athena SELECT smoke test.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=None,
        help="If set, write load-table JSON and Athena smoke text under this directory.",
    )
    parser.add_argument(
        "--metadata-snapshot-out",
        type=Path,
        default=None,
        help="Write full Iceberg metadata snapshot + P2 validation "
        "(e.g. results/metadata-after-alter.json after schema evolution).",
    )
    args = parser.parse_args(argv)

    contract_path = args.contract
    if not contract_path.is_absolute():
        contract_path = (Path.cwd() / contract_path).resolve()
    else:
        contract_path = contract_path.resolve()

    if not contract_path.is_file():
        print(f"error: contract file not found: {contract_path}", file=sys.stderr)
        return 2

    try:
        contract = load_and_validate(contract_path)
        plan = _apply_poc_env_overrides(render(contract, schema_index=args.schema_index))
    except OdcsValidationError as e:
        print("error: ODCS validation failed:", file=sys.stderr)
        for msg in e.errors:
            print(f"  {msg}", file=sys.stderr)
        return 1
    except OdcsLoaderError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    catalog_props = _glue_catalog_properties()
    catalog = GlueCatalog(args.catalog_name, **catalog_props)
    identifier = (plan.namespace, plan.table_name)

    print("== 1) PyIceberg load_table ==")
    print(f"identifier: {identifier[0]!r}.{identifier[1]!r}")
    try:
        loaded = catalog.load_table(identifier)
    except NoSuchTableError as e:
        print(f"error: table not found in Glue catalog: {e}", file=sys.stderr)
        return 4
    except Exception as e:
        print(f"error: load_table failed: {e}", file=sys.stderr)
        return 1

    summary = _load_table_summary(loaded)
    print(json.dumps(summary, indent=2))
    if args.results_dir:
        args.results_dir.mkdir(parents=True, exist_ok=True)
        out_meta = args.results_dir / "metadata-from-load-table.json"
        out_meta.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"wrote: {out_meta}")

    if args.metadata_snapshot_out:
        snap = collect_iceberg_metadata_snapshot(loaded, identifier)
        phys = extract_iceberg_physical_spec_from_contract(contract, schema_index=args.schema_index)
        p2_errors = validate_format_version_and_tblproperties(
            snap,
            expected_format_version=phys.format_version,
            expected_tbl_properties=phys.tbl_properties,
        )
        out_snap = args.metadata_snapshot_out
        if not out_snap.is_absolute():
            out_snap = (Path.cwd() / out_snap).resolve()
        out_snap.parent.mkdir(parents=True, exist_ok=True)
        applied_prev: Any = None
        input_prev: Any = None
        if out_snap.is_file():
            try:
                prev_doc = json.loads(out_snap.read_text(encoding="utf-8"))
                if isinstance(prev_doc, dict):
                    applied_prev = prev_doc.get("applied_add_columns")
                    input_prev = prev_doc.get("input")
            except (json.JSONDecodeError, OSError):
                pass
        doc = {
            "contract": str(contract_path),
            "snapshot_kind": "post_verify_load_table",
            "iceberg_metadata": dict(snap),
            "validation": {
                "p2_format_version_and_tblproperties_ok": len(p2_errors) == 0,
                "errors": list(p2_errors),
            },
        }
        if applied_prev is not None:
            doc["applied_add_columns"] = applied_prev
        if input_prev is not None:
            doc["alter_input"] = input_prev
        out_snap.write_text(json.dumps(doc, indent=2, sort_keys=False), encoding="utf-8")
        print(f"wrote: {out_snap}")

    dc_server = args.datacontract_server
    if not dc_server or dc_server == "all":
        athena_srv = _first_athena_server(contract)
        if not dc_server and athena_srv:
            # datacontract-cli identifies servers by the ``server`` field, not ``id`` (gotcha #9
            # in findings.md — this diverges from how ODCS spec describes the two fields).
            # Fall back to ``id`` only if ``server`` is missing, to keep older contracts working.
            dc_server = (
                str(athena_srv.get("server") or "").strip()
                or str(athena_srv.get("id") or "").strip()
                or "all"
            )
        elif not dc_server:
            dc_server = "all"

    if not args.skip_datacontract:
        print("\n== 2) datacontract test (Athena server) ==")
        print(f"server filter: {dc_server!r}")
        code_dc, dc_text = _run_datacontract_test(contract_path, dc_server if dc_server != "all" else None)
        print(dc_text)
        if code_dc != 0:
            print("error: datacontract test did not pass.", file=sys.stderr)
            return 10 + code_dc
    else:
        print("\n== 2) datacontract test SKIPPED ==")

    if not args.skip_athena:
        print("\n== 3) Athena SELECT smoke ==")
        athena_srv = _first_athena_server(contract)
        if not athena_srv:
            print("error: no server with type 'athena' in contract; cannot run Athena smoke.", file=sys.stderr)
            return 5
        staging = str(athena_srv.get("stagingDir") or "").strip()
        if not staging:
            print("error: Athena server missing stagingDir (S3 output for query results).", file=sys.stderr)
            return 5
        catalog_name = str(athena_srv.get("catalog") or "AwsDataCatalog").strip()
        # Use the same Glue database as ``load_table`` (``plan.namespace`` honors POC_GLUE_DATABASE).
        db = str(plan.namespace).strip()
        print(f"Athena context: Catalog={catalog_name!r} Database={db!r} Table={plan.table_name!r}")
        wg = os.environ.get("POC_ATHENA_WORKGROUP", "").strip() or None
        poll_sec = float(os.environ.get("POC_ATHENA_POLL_SEC", "120").strip() or "120")
        boto_kw = _athena_boto_kwargs(athena_srv)
        code_at, at_text = _athena_smoke(
            database=db,
            table=plan.table_name,
            catalog=catalog_name,
            output_location=staging,
            boto_kwargs=boto_kw,
            workgroup=wg,
            poll_sec=poll_sec,
        )
        print(at_text)
        if args.results_dir:
            out_at = args.results_dir / "athena-smoke-test.txt"
            out_at.write_text(at_text + "\n", encoding="utf-8")
            print(f"wrote: {out_at}")
        if code_at != 0:
            print("error: Athena smoke query failed.", file=sys.stderr)
            return 20 + code_at
    else:
        print("\n== 3) Athena SELECT smoke SKIPPED ==")

    print("\nok: all requested verification steps completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
