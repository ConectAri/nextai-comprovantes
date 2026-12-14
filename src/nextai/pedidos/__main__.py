"""Gera a tabela única de pedidos e grava em Parquet.

Uso: PYTHONPATH=src python -m nextai.pedidos [--base DIR] [--saida ARQUIVO]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nextai.pedidos import anexar_gabarito, gravar_parquet, montar_tabela, resumir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument(
        "--saida", type=Path, default=Path("data/processed/pedidos.parquet")
    )
    args = parser.parse_args()

    tabela = montar_tabela(args.base)
    print(json.dumps(resumir(tabela), ensure_ascii=False, indent=2))
    # O gabarito entra depois da extração, só como coluna para a avaliação.
    tabela = anexar_gabarito(tabela, args.base / "treino" / "respostas_treino.csv")
    gravar_parquet(tabela, args.saida)
    print(f"gravado em {args.saida}")


if __name__ == "__main__":
    main()
