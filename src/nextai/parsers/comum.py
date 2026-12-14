"""Tipos e funções usados pelos três parsers."""

from __future__ import annotations

import re
from dataclasses import dataclass

CAMPOS = (
    "protocolo",
    "data",
    "valor",
    "favorecido",
    "cnpj",
    "centro_custo",
    "forma",
    "conta_destino",
    "via",
)
RE_PROTOCOLO = re.compile(r"PAG-\d{4}-\d{6}")


@dataclass(frozen=True)
class RegistroBruto:
    """Um registro como está no arquivo, antes de qualquer normalização."""

    arquivo: str
    linha: int
    formato: str  # xml, txt ou excel
    layout: str
    campos: dict[str, object]
    aba: str | None = None
    defeitos: tuple[str, ...] = ()
    incompleto: bool = False
    cortados: frozenset[str] = frozenset()  # campos que o corte da linha atingiu
    via_padrao: int | None = None  # via que o layout assume quando nada é informado


def campos_so_com_protocolo(trecho: str) -> dict[str, object]:
    """Para registros irrecuperáveis: só o protocolo, se estiver inteiro."""
    campos: dict[str, object] = dict.fromkeys(CAMPOS)
    if achado := RE_PROTOCOLO.search(trecho):
        campos["protocolo"] = achado.group()
    return campos


def decodificar(dados: bytes) -> str:
    """UTF-8 quando possível; os demais arquivos são Latin-1 ou CP1252."""
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Só o cp1252 tem caracteres imprimíveis entre 0x80 e 0x9F.
        cp1252 = any(0x80 <= byte <= 0x9F for byte in dados)
        return dados.decode("cp1252" if cp1252 else "latin-1")
