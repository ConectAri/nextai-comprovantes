"""Leitor dos pedidos por e-mail (um arquivo .eml por pedido)."""

from __future__ import annotations

import re
from email import message_from_bytes, policy
from email.utils import parsedate_to_datetime
from pathlib import Path

from nextai.pedidos.comum import FUSO, PedidoBruto

RE_FECHO = re.compile(
    r"^[ \t]*(?:obrigad[oa]|atenciosamente|att|abraços?|grat[oa]|valeu)[,.!]?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)


def _reparar(cabecalho: str) -> str:
    """Há remetentes com acento sem codificação; o `email` os guarda como surrogates."""
    return cabecalho.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def separar_assinatura(texto: str) -> tuple[str, str | None, str | None]:
    """Devolve (corpo, nome, área) usando o último fecho ('Obrigado,' etc.)."""
    fechos = list(RE_FECHO.finditer(texto))
    if not fechos:
        return texto, None, None
    fecho = fechos[-1]
    linhas = [x.strip() for x in texto[fecho.end() :].split("\n") if x.strip()]
    nome, area = (*linhas[:2], None, None)[:2]
    return texto[: fecho.start()], nome, area


def ler_eml(caminho: Path) -> PedidoBruto:
    mensagem = message_from_bytes(caminho.read_bytes(), policy=policy.default)
    parte = mensagem.get_body(preferencelist=("plain",))
    if parte is None:
        raise ValueError(f"{caminho.name}: e-mail sem parte de texto")
    texto = parte.get_content().replace("\r\n", "\n")
    corpo, nome_assinatura, area = separar_assinatura(texto)
    remetente = mensagem["From"].addresses[0]
    data_hora = parsedate_to_datetime(str(mensagem["Date"]))
    if data_hora.tzinfo is None:
        data_hora = data_hora.replace(tzinfo=FUSO)
    return PedidoBruto(
        id_pedido=caminho.stem,
        origem="email",
        data_hora=data_hora.astimezone(FUSO),
        texto=texto,
        corpo=corpo,
        nome=_reparar(remetente.display_name) or None,
        email=remetente.addr_spec.lower() or None,
        area_declarada=area,
        nome_assinatura=nome_assinatura,
    )
