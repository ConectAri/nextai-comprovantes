"""Respostas ao solicitante e a guarda que impede dado bancário nelas (regra 4).

As respostas só recebem fornecedor, data, valor e o que falta: nada de conta nem
código de barras chega até aqui.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

MAX_LINHAS = 5
MAX_DIGITOS = 4  # no máximo os 4 últimos dígitos de uma conta

RE_DATA = r"\b\d{2}/\d{2}/\d{4}\b"
RE_VALOR = r"R\$ ?\d{1,3}(?:\.\d{3})*,\d{2}(?!\d)"
# Dígitos seguidos, mesmo separados por espaço, ponto, barra, traço ou sublinhado.
RE_SEQUENCIA = rf"\d(?:[\s./_-]*\d){{{MAX_DIGITOS},}}"

RESPOSTA_DE_ESCALADA = (
    "Olá! Encaminhei o seu pedido ao time financeiro, que vai retornar.\nObrigado!"
)


def formatar_data(dia: date) -> str:
    return dia.strftime("%d/%m/%Y")


def formatar_valor(valor: Decimal) -> str:
    """1234.5 vira 'R$ 1.234,50'."""
    americano = f"{valor:,.2f}"
    return "R$ " + americano.translate(str.maketrans(",.", ".,"))


def resposta_de_envio(fornecedor: str, dia: date, valor: Decimal) -> str:
    return (
        "Olá! O comprovante do pagamento segue em anexo.\n"
        f"Fornecedor: {fornecedor}\n"
        f"Data: {formatar_data(dia)} | Valor: {formatar_valor(valor)}\n"
        "Qualquer dúvida, estou à disposição."
    )


def resposta_de_pergunta(falta: str) -> str:
    """Não lista pagamentos: quem pergunta pode não ter permissão para vê-los."""
    return (
        "Olá! Para localizar o comprovante certo, preciso de mais uma informação.\n"
        f"Pode me informar {falta}?\n"
        "Assim que receber, dou andamento. Obrigado!"
    )


def reprovar(resposta: str) -> str | None:
    """O motivo para não usar a resposta; None quando ela passa."""
    if len(resposta.strip().splitlines()) > MAX_LINHAS:
        return f"mais de {MAX_LINHAS} linhas"
    # Data e valor saem antes; o 'x' evita juntar os dígitos ao redor.
    resto = re.sub(RE_VALOR, "x", re.sub(RE_DATA, "x", resposta))
    if re.search(RE_SEQUENCIA, resto):
        return "sequência longa de dígitos"
    return None
