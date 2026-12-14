"""Leitor da exportação do canal do Slack."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from nextai.pedidos.comum import FUSO, PedidoBruto


def ler_slack(caminho: Path) -> list[PedidoBruto]:
    mensagens = json.loads(caminho.read_text(encoding="utf-8"))["messages"]
    return [
        PedidoBruto(
            id_pedido=m["pedido_id"],
            origem="slack",
            data_hora=datetime.fromtimestamp(float(m["ts"]), FUSO),
            texto=m["text"],
            corpo=m["text"],
            nome=m.get("user_name") or None,
            id_slack=m.get("user") or None,
        )
        for m in mensagens
    ]
