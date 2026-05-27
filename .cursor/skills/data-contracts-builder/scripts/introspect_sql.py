"""Parser de DDL Iceberg para extrair schema pronto pra ODCS.

Usa sqlglot para parsear CREATE TABLE e extrair:
- database/table
- colunas (nome, tipo SQL)
- coluna particionada (via PARTITIONED BY)
- location S3 (pra derivar layer)

Não tenta adivinhar descrição/primary key/required — isso o usuário preenche.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import sqlglot
from sqlglot import exp


# Mapeamento SQL → ODCS logicalType (v3.1.0)
# Referência: https://bitol-io.github.io/open-data-contract-standard/v3.1.0/schema/
SQL_TO_LOGICAL: dict[str, str] = {
    "INT": "integer",
    "INTEGER": "integer",
    "BIGINT": "integer",
    "SMALLINT": "integer",
    "TINYINT": "integer",
    "FLOAT": "number",
    "DOUBLE": "number",
    "DECIMAL": "number",
    "NUMERIC": "number",
    "REAL": "number",
    "STRING": "string",
    "VARCHAR": "string",
    "CHAR": "string",
    "TEXT": "string",
    "BOOLEAN": "boolean",
    "BOOL": "boolean",
    "DATE": "date",
    "TIMESTAMP": "timestamp",
    "TIMESTAMPTZ": "timestamp",
    "DATETIME": "timestamp",
    "TIME": "time",
    "ARRAY": "array",
    "STRUCT": "object",
    "MAP": "object",
}


def _sql_type_to_logical(sql_type: str) -> str:
    base = re.split(r"[(<]", sql_type.upper(), maxsplit=1)[0].strip()
    return SQL_TO_LOGICAL.get(base, "string")


def _extract_layer_from_s3_path(location: str | None) -> str | None:
    """Deriva a camada ('raw'/'context'/'semantic') do padrão de bucket Localiza.

    Padrão: s3://m7-us-east-1-{layer}-layer-{env}/{squad}/{table}
    """
    if not location:
        return None
    m = re.search(r"m7-[a-z0-9-]+-(raw|context|semantic)-layer", location)
    return m.group(1) if m else None


def parse_ddl(ddl: str) -> dict[str, Any]:
    """Extrai informações estruturadas de um CREATE TABLE.

    Retorna dict com chaves: database, table, location, layer, partitioned_by,
    table_properties, columns (lista de {name, sql_type, logical_type, physical_type}).
    """
    parsed = sqlglot.parse_one(ddl, dialect="hive")
    if not isinstance(parsed, exp.Create):
        raise ValueError(f"DDL não é um CREATE TABLE (é {type(parsed).__name__})")

    this = parsed.this
    schema_node = this if isinstance(this, exp.Schema) else None
    table_node = schema_node.this if schema_node else this

    db = table_node.db if hasattr(table_node, "db") and table_node.db else None
    table_name = table_node.name

    columns: list[dict[str, Any]] = []
    if schema_node:
        for col in schema_node.expressions:
            if isinstance(col, exp.ColumnDef):
                sql_type = col.args.get("kind")
                sql_type_str = sql_type.sql(dialect="hive") if sql_type is not None else "STRING"
                logical = _sql_type_to_logical(sql_type_str)
                columns.append(
                    {
                        "name": col.name,
                        "sql_type": sql_type_str,
                        "logical_type": logical,
                        "physical_type": sql_type_str.lower(),
                    }
                )

    # PARTITIONED BY — aceita formas `day(col)`, `col`, `col type`, e chains tipo
    # Day(TsOrDsToDate(Column(...))) que o sqlglot gera pra Iceberg/Hive.
    partitioned_by: list[dict[str, Any]] = []
    properties = parsed.args.get("properties")

    def _find_column(node: Any) -> str | None:
        """Walk recursive para achar o primeiro exp.Column (nome da coluna real)."""
        if node is None:
            return None
        if isinstance(node, exp.Column):
            return node.name
        if isinstance(node, exp.ColumnDef):
            return node.name
        for child in node.walk():
            # walk retorna (node, parent, key) ou só node dependendo da versão
            n = child[0] if isinstance(child, tuple) else child
            if isinstance(n, exp.Column):
                return n.name
        return None

    if properties:
        for prop in properties.expressions:
            if isinstance(prop, exp.PartitionedByProperty):
                inner = prop.this
                exprs = inner.expressions if hasattr(inner, "expressions") else [inner]
                for i, e in enumerate(exprs, start=1):
                    transform: str | None = None
                    col_name: str | None = None

                    if isinstance(e, exp.ColumnDef):
                        col_name = e.name
                    elif isinstance(e, exp.Column):
                        col_name = e.name
                    elif isinstance(e, exp.Func) or isinstance(e, exp.Anonymous):
                        transform = getattr(e, "key", None) or getattr(e, "name", None)
                        col_name = _find_column(e)
                    else:
                        col_name = getattr(e, "name", None) or _find_column(e)

                    partitioned_by.append(
                        {"column": col_name, "transform": transform, "position": i}
                    )

    # LOCATION e TBLPROPERTIES
    location = None
    table_properties: dict[str, str] = {}
    if properties:
        for prop in properties.expressions:
            if isinstance(prop, exp.LocationProperty):
                val = prop.this
                location = val.name if hasattr(val, "name") else str(val).strip("'\"")
            elif isinstance(prop, exp.Property):
                k = prop.name
                v = prop.args.get("value")
                if v is not None:
                    table_properties[k] = v.name if hasattr(v, "name") else str(v).strip("'\"")

    # Marcar colunas particionadas
    part_by_name = {p["column"]: p for p in partitioned_by}
    for col in columns:
        if col["name"] in part_by_name:
            col["partitioned"] = True
            col["partition_key_position"] = part_by_name[col["name"]]["position"]
            col["partition_transform"] = part_by_name[col["name"]]["transform"]
        else:
            col["partitioned"] = False

    return {
        "database": db,
        "table": table_name,
        "location": location,
        "layer": _extract_layer_from_s3_path(location),
        "partitioned_by": partitioned_by,
        "table_properties": table_properties,
        "columns": columns,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Parseia DDL Iceberg para estrutura ODCS-ready")
    parser.add_argument("ddl_file", help="Caminho do arquivo .sql")
    parser.add_argument("--pretty", action="store_true", help="JSON indentado")
    args = parser.parse_args()

    ddl_path = Path(args.ddl_file)
    if not ddl_path.exists():
        print(f"Arquivo não encontrado: {ddl_path}", file=sys.stderr)
        return 1

    ddl = ddl_path.read_text(encoding="utf-8")
    try:
        result = parse_ddl(ddl)
    except Exception as e:
        print(f"Erro parseando DDL: {e}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
