"""Identifica o solicitante no cadastro. A área vale só a do cadastro (D-015)."""

from __future__ import annotations

import re
from collections.abc import Sequence

from nextai.cadastros import Solicitante
from nextai.parsers.normalizacao import normalizar_nome
from nextai.pedidos.comum import PedidoBruto


def identificar(
    pedido: PedidoBruto, solicitantes: Sequence[Solicitante]
) -> tuple[Solicitante | None, list[str]]:
    """E-mail ou id_slack mandam. O nome só identifica quando não há nenhum dos dois.

    Um identificador desconhecido nunca cai para o nome: qualquer um pode assinar
    com o nome de um colega.
    """
    defeitos: list[str] = []
    nome = normalizar_nome(pedido.nome)
    if pedido.email or pedido.id_slack:
        achados = [
            s
            for s in solicitantes
            if (pedido.email and s.email == pedido.email)
            or (pedido.id_slack and s.id_slack == pedido.id_slack)
        ]
    else:
        achados = [s for s in solicitantes if nome and normalizar_nome(s.nome) == nome]
        defeitos.append("solicitante_identificado_so_por_nome")

    if len(achados) != 1:
        codigo = "solicitante_ambiguo" if achados else "solicitante_nao_cadastrado"
        return None, [*defeitos, codigo]
    solicitante = achados[0]
    esperado = normalizar_nome(solicitante.nome)
    if nome and nome != esperado:
        defeitos.append("solicitante_nome_diverge_do_cadastro")
    assinatura = normalizar_nome(pedido.nome_assinatura)
    if assinatura and assinatura != esperado:
        defeitos.append("assinatura_diverge_do_cadastro")
    return solicitante, defeitos


def area_declarada_no_texto(corpo: str, areas: Sequence[str]) -> str | None:
    """'sou do RH', 'aqui é da área de Finanças'. Serve só para medir divergência."""
    opcoes = "|".join(map(re.escape, areas))
    achado = re.search(
        r"\b(?:sou|aqui é|falo)\s+(?:do|da|de)\s+"
        rf"(?:(?:time|área|setor|departamento)\s+(?:de\s+)?)?({opcoes})\b",
        corpo,
        re.IGNORECASE,
    )
    return achado.group(1) if achado else None
