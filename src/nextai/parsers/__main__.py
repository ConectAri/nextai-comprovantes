"""Gera a tabela única de comprovantes e grava em Parquet.

Uso: PYTHONPATH=src python -m nextai.parsers [--base DIR] [--saida ARQUIVO]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nextai.parsers import gravar_parquet, montar_tabela, resumir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument(
        "--saida", type=Path, default=Path("data/processed/comprovantes.parquet")
    )
    args = parser.parse_args()

    tabela = montar_tabela(args.base)
    print(json.dumps(resumir(tabela), ensure_ascii=False, indent=2))
    gravar_parquet(tabela, args.saida)
    print(f"gravado em {args.saida}")


if __name__ == "__main__":
    main()
