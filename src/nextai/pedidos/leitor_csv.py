"""Leitor dos pedidos em CSV."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from nextai.pedidos.comum import FUSO, PedidoBruto

COLUNAS = {"id_pedido", "data_hora", "solicitante", "email", "area", "texto"}


def ler_csv(caminho: Path) -> list[PedidoBruto]:
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if faltando := COLUNAS - set(leitor.fieldnames or ()):
            raise ValueError(f"{caminho.name}: faltam as colunas {sorted(faltando)}")
        return [
            PedidoBruto(
                id_pedido=linha["id_pedido"].strip(),
                origem="csv",
                data_hora=datetime.strptime(
                    linha["data_hora"].strip(), "%Y-%m-%d %H:%M"
                ).replace(tzinfo=FUSO),
                texto=linha["texto"],
                corpo=linha["texto"],
                nome=linha["solicitante"].strip() or None,
                email=linha["email"].strip().lower() or None,
                area_declarada=linha["area"].strip() or None,
            )
            for linha in leitor
        ]
