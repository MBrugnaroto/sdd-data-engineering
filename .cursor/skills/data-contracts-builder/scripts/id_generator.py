"""Gerador de UUID v5 determinístico para contratos de dados ODCS.

Mesmo dataset (tenant/domain/dataProduct/name) → mesmo UUID, sempre. Isso permite
que atualizações do contrato preservem o `id` sem depender de estado.

Namespace fixo (nunca mude): 6b3f5e20-4c9a-5a7d-9f2e-8b1d3c4f5a6b (gerado via
uuid.uuid4 uma única vez; fixar aqui garante reprodutibilidade entre máquinas).
"""
from __future__ import annotations

import argparse
import sys
import uuid

# Namespace fixo para contratos M7-DS. NUNCA mude este valor em produção.
NAMESPACE_M7_DS = uuid.UUID("6b3f5e20-4c9a-5a7d-9f2e-8b1d3c4f5a6b")


def generate_contract_id(
    tenant: str | None,
    domain: str,
    data_product: str,
    name: str,
) -> str:
    """Gera UUID v5 determinístico a partir da identidade lógica do contrato.

    Tenant é opcional no ODCS — quando ausente, usa a string "_" como placeholder
    para manter o namespace estável (senão duas chamadas com tenant=None/tenant=""
    poderiam gerar UUIDs diferentes).
    """
    tenant_part = (tenant or "_").strip().lower()
    key = f"{tenant_part}/{domain.strip().lower()}/{data_product.strip().lower()}/{name.strip().lower()}"
    return str(uuid.uuid5(NAMESPACE_M7_DS, key))


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera UUID v5 determinístico para contrato ODCS")
    parser.add_argument("--tenant", default=None, help="Tenant (opcional)")
    parser.add_argument("--domain", required=True)
    parser.add_argument("--data-product", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    print(generate_contract_id(args.tenant, args.domain, args.data_product, args.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
