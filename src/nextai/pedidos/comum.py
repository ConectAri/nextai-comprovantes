"""Tipos usados pelos três leitores de pedidos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")  # D-017


@dataclass(frozen=True)
class PedidoBruto:
    """Um pedido como chegou, antes da extração."""

    id_pedido: str
    origem: str  # csv, slack ou email
    data_hora: datetime  # sempre com fuso
    texto: str  # mensagem inteira
    corpo: str  # sem a assinatura; é o que a extração lê
    nome: str | None = None
    email: str | None = None
    id_slack: str | None = None
    area_declarada: str | None = None  # nunca vale como permissão (D-015)
    nome_assinatura: str | None = None
