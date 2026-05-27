"""Orquestrador principal: recebe answers.json, gera contrato ODCS completo.

Fluxo:
1. Carrega answers.json (preenchido pelo agente após questionário).
2. Deriva campos automáticos (id UUID v5, timestamps, dataProduct se ausente).
3. Renderiza via render.py.
4. Valida via validate.py (schema + lint Localiza).
5. Se é atualização, roda version_bumper.py pra sugerir bump e aplicar.
6. Grava no destino (`data-contracts/<db>.<table>.odcs.yaml` por default).

Não conversa com o usuário — o agente é quem faz as perguntas. Este script
é puramente determinístico a partir do JSON de input.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from id_generator import generate_contract_id
from render import render_yaml, render_json
from validate import load_contract, validate_against_schema, lint_localiza
from version_bumper import diff as semver_diff, suggested_bump, _bump


ANSWERS_SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "schemas"
    / "answers.schema.json"
)


LAYER_ALIASES = {
    "bronze": "raw",
    "silver": "context",
    "gold": "semantic",
    "raw": "raw",
    "context": "context",
    "semantic": "semantic",
}


# Colunas de auditoria obrigatórias na convenção Localiza M7-DS.
# Se o usuário não as informar (nem vierem do DDL), a skill deve inseri-las
# automaticamente — são colunas de lineage operacional que TODA tabela do
# data lake tem, não é opcional. Inserir em ordem estável no FINAL da lista
# de properties, preservando a ordem natural das colunas de negócio antes.
AUDIT_COLUMNS: list[dict[str, Any]] = [
    {
        "name": "dl_created_at",
        "logicalType": "timestamp",
        "physicalType": "timestamp",
        "description": (
            "Timestamp UTC de quando o registro foi criado no data lake. "
            "Preenchido pelo pipeline de ingestão. Coluna de auditoria obrigatória."
        ),
        "required": True,
    },
    {
        "name": "dl_updated_at",
        "logicalType": "timestamp",
        "physicalType": "timestamp",
        "description": (
            "Timestamp UTC da última atualização do registro no data lake. "
            "Preenchido/atualizado pelo pipeline a cada escrita. Coluna de auditoria obrigatória."
        ),
        "required": True,
    },
    {
        "name": "dl_applied_by",
        "logicalType": "string",
        "physicalType": "string",
        "description": (
            "Identificação do processo/job responsável pela última gravação "
            "do registro (ex: nome do job Glue, usuário, pipeline id). "
            "Coluna de auditoria obrigatória."
        ),
        "required": True,
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_answers(answers: dict[str, Any]) -> list[str]:
    """Valida `answers.json` contra `assets/schemas/answers.schema.json`.

    Usado pelo modo batch para falhar rápido (exit 2) antes de qualquer
    enrich/render, com mensagens estruturadas que apontam o caminho e o
    campo faltante/inválido. O modo interativo não chama este validador:
    lá o agente já fez perguntas guiadas e a validação final acontece no
    contrato renderizado via `validate_against_schema` + `lint_localiza`.

    Retorna lista de erros legíveis (vazia = válido).
    """
    with open(ANSWERS_SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)

    validator = jsonschema.Draft202012Validator(schema)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(answers), key=lambda e: list(e.absolute_path)):
        path = ".".join(str(p) for p in err.absolute_path) or "<root>"
        missing = ""
        if err.validator == "required":
            missing_field = err.message.split("'")[1] if "'" in err.message else ""
            if missing_field:
                missing = f" missing: {missing_field}"
        errors.append(f"[{path}] {err.message}{missing}")
    return errors


def _normalize_layer(layer: str | None) -> str | None:
    if not layer:
        return None
    return LAYER_ALIASES.get(layer.strip().lower(), layer.strip().lower())


def _ensure_list(custom_props: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return list(custom_props or [])


def _upsert_custom(custom: list[dict[str, Any]], property_name: str, value: Any, description: str | None = None) -> None:
    for c in custom:
        if c.get("property") == property_name:
            c["value"] = value
            if description and not c.get("description"):
                c["description"] = description
            return
    entry: dict[str, Any] = {"property": property_name, "value": value}
    if description:
        entry["description"] = description
    custom.append(entry)


def _ensure_audit_columns(schema_objects: list[dict[str, Any]]) -> list[str]:
    """Garante que cada objeto do schema tem as colunas de auditoria M7-DS.

    As colunas `dl_created_at`, `dl_updated_at` e `dl_applied_by` são de
    lineage operacional e TODA tabela do data lake Localiza tem que tê-las.
    Comportamento:

    1. Se a coluna **não existe** no schema → injeta do zero com o entry
       canônico de AUDIT_COLUMNS (avisa via warnings[]).
    2. Se a coluna **existe mas está incompleta** (faltou `description`,
       `logicalType`, `physicalType`, `id` ou `required`) → faz backfill
       silencioso dos campos ausentes com o canônico. Isso evita que o
       agente fique preso em modo interativo pedindo descrição para colunas
       de auditoria — a semântica delas é fixa por convenção, não há o que
       perguntar ao usuário. Fields que o usuário já preencheu (ex: uma
       description custom do time) são **preservados** como estão.
    3. Se a coluna existe e está completa → mantida inalterada.

    Retorna lista de avisos legíveis (vazia = nada foi injetado) para o
    agente poder comunicar ao usuário quais colunas a skill adicionou do
    zero. Backfills silenciosos (caso 2) não geram warning porque a coluna
    já estava declarada pelo usuário — só completamos metadados canônicos.
    """
    warnings: list[str] = []
    audit_by_name = {c["name"].lower(): c for c in AUDIT_COLUMNS}
    for obj in schema_objects or []:
        props = obj.get("properties")
        if not isinstance(props, list):
            props = []
            obj["properties"] = props
        obj_label = obj.get("name") or obj.get("physicalName") or "<objeto>"

        # Pass 1: backfill de entries existentes com metadados canônicos.
        # `id` segue a convenção `{name}_prop` usada no resto da skill (ver
        # scripts/introspect_sql.py). `required=True` porque auditoria não
        # pode ser null — o DQ suggester já tem regra para gerar
        # `nullValues mustBe 0` automaticamente.
        existing_names: set[str] = set()
        for p in props:
            if not isinstance(p, dict):
                continue
            name = p.get("name")
            if not name:
                continue
            lname = str(name).lower()
            existing_names.add(lname)
            canonical = audit_by_name.get(lname)
            if not canonical:
                continue
            p.setdefault("id", f"{canonical['name']}_prop")
            p.setdefault("logicalType", canonical["logicalType"])
            p.setdefault("physicalType", canonical["physicalType"])
            p.setdefault("description", canonical["description"])
            p.setdefault("required", canonical["required"])

        # Pass 2: inject audit columns that are still missing.
        for audit_col in AUDIT_COLUMNS:
            if audit_col["name"].lower() in existing_names:
                continue
            entry = {
                "id": f"{audit_col['name']}_prop",
                "name": audit_col["name"],
                "logicalType": audit_col["logicalType"],
                "physicalType": audit_col["physicalType"],
                "description": audit_col["description"],
                "required": audit_col["required"],
            }
            props.append(entry)
            warnings.append(
                f"schema[{obj_label}]: coluna de auditoria '{audit_col['name']}' "
                f"injetada automaticamente (convenção Localiza M7-DS)."
            )
    return warnings


def enrich_answers(
    answers: dict[str, Any],
    old_contract: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Preenche campos derivados: id, timestamps, defaults, normalizações."""
    a = dict(answers)

    # apiVersion/kind fixos
    a.setdefault("apiVersion", "v3.1.0")
    a.setdefault("kind", "DataContract")

    # Layer normalizada
    if a.get("layer"):
        a["layer"] = _normalize_layer(a["layer"])

    # domain NÃO é mais derivado automaticamente do squad — é uma decisão
    # editorial que o agente deve ter perguntado ao usuário. Se não veio,
    # validate.py vai reclamar depois. Não adivinhe.

    # dataProduct derivado
    if not a.get("dataProduct"):
        db = a.get("database_name")
        tb = a.get("table_name")
        if db and tb:
            a["dataProduct"] = f"{db}.{tb}"

    # name derivado
    if not a.get("name"):
        db = a.get("database_name")
        tb = a.get("table_name")
        if db and tb:
            a["name"] = f"{db}_{tb}_v1"

    # ID determinístico — exige domain (não derivamos mais do squad).
    if not a.get("id"):
        if not a.get("domain"):
            raise ValueError(
                "answers.json precisa informar 'domain' explicitamente. "
                "O agente deve ter perguntado ao usuário — a skill não deriva "
                "mais 'domain' a partir do squad path automaticamente."
            )
        a["id"] = generate_contract_id(
            tenant=a.get("tenant"),
            domain=a["domain"],
            data_product=a["dataProduct"],
            name=a["name"],
        )

    # Timestamps customProperties — sempre presentes na convenção Localiza
    now = _now_iso()
    custom = _ensure_list(a.get("customProperties"))

    # Preservar createdTs se vier de contrato antigo
    if old_contract:
        old_custom = {
            c.get("property"): c.get("value")
            for c in (old_contract.get("customProperties") or [])
            if c.get("property")
        }
        original_created = old_custom.get("contractCreatedTs")
        _upsert_custom(
            custom,
            "contractCreatedTs",
            original_created or now,
            "Timestamp UTC de criação do contrato (imutável).",
        )
    else:
        _upsert_custom(
            custom,
            "contractCreatedTs",
            now,
            "Timestamp UTC de criação do contrato (imutável).",
        )

    _upsert_custom(
        custom,
        "contractUpdatedTs",
        now,
        "Timestamp UTC da última atualização do contrato.",
    )

    # targetLayer como custom prop (convenção Localiza).
    # Observação: o `squad` (ex: ll/ds/sp/hal) NÃO é persistido em customProperties —
    # a informação de squad fica em `team.name` (1 segmento) + path S3 dos servers.
    # `squad` é input do orquestrador (answers.json) só para derivar o path S3 default.
    if a.get("layer"):
        _upsert_custom(
            custom,
            "targetLayer",
            a["layer"],
            "Camada alvo do Data Lake Localiza (raw/context/semantic).",
        )

    a["customProperties"] = custom

    # Normalizar team:
    #   - members vira lista
    #   - team.name: rejeita path com '/' (deve ser um único segmento)
    #   - businessOwner / technicalOwner: migram para team.customProperties
    team = a.get("team") or {}
    if team:
        if "members" in team and not isinstance(team["members"], list):
            team["members"] = [team["members"]]

        # team.name não pode ter '/' — é um único segmento do squad
        t_name = team.get("name")
        if t_name and "/" in str(t_name):
            raise ValueError(
                f"team.name='{t_name}' contém '/'. Use apenas um segmento do "
                f"squad path (ex: 'hal', 'ds', 'll') — nunca o path inteiro. "
                f"O agente deve ter perguntado ao usuário qual segmento usar."
            )

        # businessOwner / technicalOwner vêm do answers.json em team.*
        # e são movidos para team.customProperties (chaves explícitas).
        team_custom = list(team.get("customProperties") or [])

        def _upsert_team_custom(prop: str, value: str, desc: str) -> None:
            for c in team_custom:
                if c.get("property") == prop:
                    c["value"] = value
                    if desc and not c.get("description"):
                        c["description"] = desc
                    return
            team_custom.append({"property": prop, "value": value, "description": desc})

        biz = team.pop("businessOwner", None)
        tech = team.pop("technicalOwner", None)
        if biz:
            _upsert_team_custom(
                "businessOwner",
                biz,
                "Responsável de negócio pelo dataset (significado e regras).",
            )
        if tech:
            _upsert_team_custom(
                "technicalOwner",
                tech,
                "Responsável técnico pelo dataset (pipeline, SLA e infraestrutura).",
            )
        if team_custom:
            team["customProperties"] = team_custom

    a["team"] = team or None

    # Version default
    a.setdefault("version", "1.0.0")
    a.setdefault("status", "draft")

    # Pré-popular todas as chaves opcionais para que StrictUndefined no Jinja
    # não quebre quando uma seção não foi informada.
    a.setdefault("tenant", None)
    a.setdefault("description", {})
    a["description"].setdefault("limitations", None)
    a["description"].setdefault("usage", None)
    a.setdefault("tags", [])
    a.setdefault("schema", [])
    a.setdefault("servers", [])
    a.setdefault("price", None)
    a.setdefault("support", [])
    # Default Localiza: se `support` veio vazio (ou foi omitido do answers.json),
    # injeta o canal base `data-contract-support`/`teams`. Documentado em
    # references/localiza-conventions.md §"Support default" e exigido pelo
    # `lint_localiza` (support precisa de pelo menos 1 canal). Sem este fallback,
    # qualquer chamada programática em batch que não monte `support` explicitamente
    # falha no lint — o que contraria o contrato de uso do batch mode.
    if not a["support"]:
        a["support"].append(
            {
                "id": "general_support",
                "channel": "data-contract-support",
                "tool": "teams",
                "description": "Canal de dúvidas gerais de Data Contracts",
                "scope": "interactive",
            }
        )
    a.setdefault("roles", [])
    a.setdefault("slaProperties", [])
    a.setdefault("authoritativeDefinitions", [])

    # Colunas de auditoria M7-DS: sempre presentes, mesmo que o usuário/DDL
    # não tenha listado. Os avisos são anexados em `_audit_warnings` para que
    # o caller (run) possa mostrá-los ao agente/usuário.
    a["_audit_warnings"] = _ensure_audit_columns(a["schema"])

    return a


def write_contract(
    text: str,
    output_dir: Path,
    database: str,
    table: str,
    fmt: str = "yaml",
) -> Path:
    contracts_dir = output_dir / "data-contracts"
    contracts_dir.mkdir(parents=True, exist_ok=True)
    ext = "yaml" if fmt == "yaml" else "json"
    out_path = contracts_dir / f"{database}.{table}.odcs.{ext}"
    out_path.write_text(text, encoding="utf-8")
    return out_path


def run(
    answers_path: Path,
    output_dir: Path,
    update_from: Path | None = None,
    fmt: str = "yaml",
    strict: bool = True,
    batch: bool = False,
) -> int:
    with open(answers_path, encoding="utf-8") as f:
        answers = json.load(f)

    # Em modo batch, validar answers.json contra o schema ANTES de qualquer
    # enrich/render. Fail-fast com exit 2 e mensagens estruturadas para que
    # o caller (CI, etl-scaffolding, chamada programática) consiga diagnosticar
    # sem precisar parsear logs. Em batch NUNCA caímos em interactive — o
    # contrato de uso é claro: JSON completo ou erro.
    if batch:
        errors = validate_answers(answers)
        if errors:
            print(
                "❌ [batch] answers.json inválido — contrato NÃO gerado. "
                "Em modo batch a skill não cai em interactive; "
                "corrija o JSON e rode de novo.",
                file=sys.stderr,
            )
            for e in errors:
                print(f"  {e}", file=sys.stderr)
            return 2

    old_contract = None
    if update_from:
        old_contract = load_contract(update_from)
        # Preserva version original até decidir o bump
        if not answers.get("version"):
            answers["version"] = old_contract.get("version", "1.0.0")

    enriched = enrich_answers(answers, old_contract=old_contract)

    # Avisos do enrich (ex: colunas de auditoria injetadas) devem ser
    # apresentados ANTES do parse para que o usuário saiba o que aconteceu
    # mesmo que a validação posterior falhe por outro motivo.
    audit_warnings = enriched.pop("_audit_warnings", [])
    for w in audit_warnings:
        print(f"ℹ️  {w}", file=sys.stderr)

    rendered = render_yaml(enriched) if fmt == "yaml" else render_json(enriched)

    # Parse pra validar
    parsed = yaml.safe_load(rendered) if fmt == "yaml" else json.loads(rendered)

    schema_errors = validate_against_schema(parsed)
    localiza_errors = lint_localiza(parsed)

    if schema_errors or localiza_errors:
        print("❌ Contrato NÃO gravado. Corrija os erros abaixo:", file=sys.stderr)
        for e in schema_errors:
            print(f"  [schema] {e}", file=sys.stderr)
        for e in localiza_errors:
            print(f"  [localiza] {e}", file=sys.stderr)
        if strict:
            return 2

    # Se for atualização, calcular bump
    if old_contract:
        changes = semver_diff(old_contract, parsed)
        bump_kind = suggested_bump(changes)
        old_version = old_contract.get("version", "1.0.0")
        if bump_kind != "none":
            new_version = _bump(old_version, bump_kind)
            parsed["version"] = new_version
            enriched["version"] = new_version
            # re-renderiza com a nova versão
            rendered = render_yaml(enriched) if fmt == "yaml" else render_json(enriched)
            print(
                f"ℹ️  version sugerida: {old_version} → {new_version} ({bump_kind})",
                file=sys.stderr,
            )
            print("Mudanças detectadas:", file=sys.stderr)
            for kind in ("major", "minor", "patch"):
                for c in changes[kind]:
                    print(f"  [{kind}] {c}", file=sys.stderr)

    out = write_contract(
        rendered,
        output_dir=output_dir,
        database=enriched["database_name"],
        table=enriched["table_name"],
        fmt=fmt,
    )
    print(f"✅ Contrato gravado em {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera contrato ODCS a partir de answers.json")
    parser.add_argument("--answers", required=True, help="Caminho do JSON com respostas do questionário")
    parser.add_argument(
        "--output-dir",
        default=".",
        help=(
            "Raiz onde a pasta 'data-contracts/' será criada. O contrato final vai "
            "sempre para <output-dir>/data-contracts/<db>.<table>.odcs.{yaml|json}. "
            "Convenção da skill: invocar sempre com --output-dir \"$(pwd)\", para "
            "que o contrato fique em $(pwd)/data-contracts/ — independente de "
            "onde o projeto está no filesystem."
        ),
    )
    parser.add_argument("--update-from", default=None, help="Contrato antigo (se for atualização)")
    parser.add_argument("--format", choices=["yaml", "json"], default="yaml")
    parser.add_argument("--no-strict", action="store_true", help="Não falha em erros de validação")
    parser.add_argument(
        "--batch",
        action="store_true",
        help=(
            "Modo batch: valida answers.json contra assets/schemas/answers.schema.json "
            "ANTES do enrich e falha com exit 2 se algo estiver faltando/inválido. "
            "Nunca cai em interactive — use para CI, retrofit em massa, chamada "
            "programática (ex: etl-scaffolding) e evals determinísticos."
        ),
    )
    args = parser.parse_args()

    return run(
        answers_path=Path(args.answers),
        output_dir=Path(args.output_dir),
        update_from=Path(args.update_from) if args.update_from else None,
        fmt=args.format,
        strict=not args.no_strict,
        batch=args.batch,
    )


if __name__ == "__main__":
    sys.exit(main())
