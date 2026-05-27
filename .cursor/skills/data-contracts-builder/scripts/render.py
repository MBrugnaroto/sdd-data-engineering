"""Renderização de contrato ODCS via Jinja2 → YAML (ou JSON).

O renderer recebe o "answers dict" (resultado consolidado do questionário)
e produz o arquivo final. A fonte da verdade é o template em
assets/templates/full.yaml.j2.

Design decision: usamos Jinja2 para gerar o YAML como texto (em vez de montar
dict em Python + yaml.safe_dump) porque queremos controlar exatamente a ordem
das chaves, comentários explicativos e layout — coisas que o safe_dump não
oferece com a mesma fidelidade.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from jinja2 import ChainableUndefined, Environment, FileSystemLoader

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "assets" / "templates"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def yaml_str(value: Any) -> str:
    """Serializa um valor Python como literal YAML seguro e legível.

    Não escapa caracteres não-ASCII (YAML é UTF-8 nativo). Para strings com
    aspas/newlines, usa aspas duplas com escape mínimo. Para booleanos, números
    e listas, delega ao yaml.safe_dump.
    """
    import yaml as _yaml

    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, dict)):
        return _yaml.safe_dump(value, default_flow_style=True, allow_unicode=True).strip()
    s = str(value)
    # Estratégia: sempre aspas duplas com escape mínimo. Simples e robusto.
    escaped = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'


def _jinja_env() -> Environment:
    # ChainableUndefined: permite `obj.foo.bar` retornar Undefined sem erro;
    # falsy em contexto booleano. Evita a fricção do StrictUndefined em um
    # template com muitos campos opcionais. Validação robusta é feita no
    # scripts/validate.py (schema oficial + lint Localiza).
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        undefined=ChainableUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["yaml_str"] = yaml_str
    return env


def render_yaml(answers: dict[str, Any]) -> str:
    """Renderiza o contrato como texto YAML.

    `answers` deve seguir o schema documentado em references/localiza-conventions.md.
    Campos ausentes que sejam opcionais serão omitidos no template.
    """
    env = _jinja_env()
    template = env.get_template("full.yaml.j2")
    return template.render(**answers, now=_now_iso)


def render_json(answers: dict[str, Any]) -> str:
    """Renderiza como JSON (parseia o YAML renderizado e re-serializa).

    Isso garante que o JSON tem exatamente o mesmo conteúdo do YAML
    (evita duplicar a lógica de template).
    """
    yaml_text = render_yaml(answers)
    data = yaml.safe_load(yaml_text)
    return json.dumps(data, indent=2, ensure_ascii=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Renderiza contrato ODCS a partir de answers.json")
    parser.add_argument("--answers", required=True, help="Caminho do answers.json")
    parser.add_argument("--format", choices=["yaml", "json"], default="yaml")
    parser.add_argument("--output", default="-", help="Caminho de saída (ou '-' para stdout)")
    args = parser.parse_args()

    with open(args.answers, encoding="utf-8") as f:
        answers = json.load(f)

    out = render_yaml(answers) if args.format == "yaml" else render_json(answers)

    if args.output == "-":
        sys.stdout.write(out)
    else:
        Path(args.output).write_text(out, encoding="utf-8")
        print(f"✅ Contrato renderizado em {args.output}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
