"""Parser dos comprovantes em TXT: `;` com cabeçalho, `|` sem cabeçalho e largura fixa."""

from __future__ import annotations

import re
from pathlib import Path

from nextai.parsers.comum import (
    CAMPOS,
    RE_PROTOCOLO,
    RegistroBruto,
    campos_so_com_protocolo,
    decodificar,
)

ORDEM_PIPE = (
    "data",
    "favorecido",
    "cnpj",
    "valor",
    "forma",
    "centro_custo",
    "protocolo",
    "via",
    "conta_destino",
)
LARGURA_FIXA = 103
FATIAS_LARGURA_FIXA = {
    "data": slice(0, 8),
    "valor": slice(8, 21),
    "cnpj": slice(21, 35),
    "favorecido": slice(35, 75),
    "centro_custo": slice(75, 85),
    "protocolo": slice(85, 99),
    "forma": slice(99, 102),
    "via": slice(102, 103),
}
RE_RODAPE = re.compile(r"(?:TOTAL[|;](\d+)[|;]-?\d+\.\d{2}|9{8}TOTAL (\d+))")

_DATA = r"(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/(?:\d{4}|\d{2})|\d{2}-[a-z]{3}-\d{4})"
_VALOR = r"(?:R\$ ?)?-?(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d+(?:[.,]\d{1,2})?)"
# Formato esperado de cada campo; serve para achar onde consertar uma linha quebrada.
VALIDADORES = {
    "protocolo": re.compile(rf"(?:{RE_PROTOCOLO.pattern})?"),
    "data": re.compile(rf"(?:{_DATA})?"),
    "valor": re.compile(rf"(?:{_VALOR})?"),
    "favorecido": re.compile(r"(?!R\$)[^\d|;]*"),
    "cnpj": re.compile(r"(?:\d{2}\.[\dO]{3}\.[\dO]{3}/ ?[\dO]{4}-\d{1,2})?"),
    "centro_custo": re.compile(r"(?:(?i:cc)[- ]?[A-Za-z]{2,3}[- ]?\d{2})?"),
    "forma": re.compile(r"[^\d|;]*"),
    "conta_destino": re.compile(r"(?:\d{3}/\d{4}/\d+-\d|BOL:\d+)?"),
    "via": re.compile(r"\d?"),
}


def _todos_validos(partes: list[str], ordem: tuple[str, ...]) -> bool:
    return len(partes) == len(ordem) and all(
        VALIDADORES[campo].fullmatch(parte) for campo, parte in zip(ordem, partes)
    )


def _ano_plausivel(campo: str, valor: str) -> bool:
    """Desfaz o corte ambíguo de data colada: '02/04/261234,56' não é ano 2612."""
    if campo != "data":
        return True
    if curto := re.fullmatch(r"\d{2}/\d{2}/(\d{2})", valor):
        return curto.group(1) in ("25", "26", "27")
    return re.search(r"(?<!\d)20\d{2}(?!\d)", valor) is not None


def separar_colados(partes: list[str], ordem: tuple[str, ...]) -> list[list[str]]:
    """Cortes válidos quando falta um delimitador (dois campos vizinhos grudados)."""
    candidatos: list[list[str]] = []
    for i, junto in enumerate(partes[: len(ordem) - 1]):
        for corte in range(1, len(junto)):
            a, b = junto[:corte], junto[corte:]
            novo = [*partes[:i], a, b, *partes[i + 1 :]]
            if (
                _todos_validos(novo, ordem)
                and _ano_plausivel(ordem[i], a)
                and _ano_plausivel(ordem[i + 1], b)
                and novo not in candidatos
            ):
                candidatos.append(novo)
    return candidatos


def remover_delimitador_extra(
    partes: list[str], ordem: tuple[str, ...]
) -> list[list[str]]:
    candidatos: list[list[str]] = []
    for i, parte in enumerate(partes):
        novo = [*partes[:i], *partes[i + 1 :]]
        if parte == "" and _todos_validos(novo, ordem) and novo not in candidatos:
            candidatos.append(novo)
    return candidatos


def _ler_delimitado(
    linha: str,
    separador: str,
    ordem: tuple[str, ...],
    arquivo: str,
    numero: int,
    layout: str,
) -> RegistroBruto:
    """Só aceita o conserto quando existe exatamente um corte válido."""
    partes = linha.split(separador)
    defeitos: tuple[str, ...] = ()
    if len(partes) != len(ordem):
        falta = len(partes) < len(ordem)
        defeitos = (f"txt_delimitador_{'faltando' if falta else 'sobrando'}",)
        recuperar = separar_colados if falta else remover_delimitador_extra
        um_de_diferenca = abs(len(partes) - len(ordem)) == 1
        candidatos = recuperar(partes, ordem) if um_de_diferenca else []
        if len(candidatos) != 1:
            return RegistroBruto(
                arquivo,
                numero,
                "txt",
                layout,
                campos_so_com_protocolo(linha),
                defeitos=(*defeitos, "txt_linha_irrecuperavel"),
                incompleto=True,
            )
        partes = candidatos[0]
    campos: dict[str, object] = dict(zip(ordem, partes))
    return RegistroBruto(arquivo, numero, "txt", layout, campos, defeitos=defeitos)


def _ler_largura_fixa(linha: str, arquivo: str, numero: int) -> RegistroBruto:
    campos: dict[str, object] = dict.fromkeys(CAMPOS)  # o layout não tem conta
    campos.update({c: linha[f].strip() for c, f in FATIAS_LARGURA_FIXA.items()})
    errada = len(linha) != LARGURA_FIXA
    # Linha curta: campos depois do corte. Linha longa: nenhuma posição é confiável.
    cortados = frozenset(
        c
        for c, f in FATIAS_LARGURA_FIXA.items()
        if len(linha) > LARGURA_FIXA or f.stop > len(linha)
    )
    return RegistroBruto(
        arquivo,
        numero,
        "txt",
        "txt_largura_fixa",
        campos,
        defeitos=("txt_largura_diferente_de_103",) if errada else (),
        incompleto=errada,
        cortados=cortados,
    )


def identificar_layout(linhas: list[str]) -> str | None:
    uteis = [x for x in linhas if x.strip() and not RE_RODAPE.fullmatch(x.rstrip())]
    uteis = uteis[:50]
    if not uteis:
        return None
    if uteis[0].startswith("protocolo;"):
        return "txt_ponto_virgula"
    if sum(x.count("|") >= 8 for x in uteis) > len(uteis) / 2:
        return "txt_pipe"
    if sum(bool(re.match(r"\d{8}[-\d]{13}", x)) for x in uteis) > len(uteis) / 2:
        return "txt_largura_fixa"
    return None


def ler_txt(caminho: Path) -> list[RegistroBruto]:
    """Ignora linhas em branco, cabeçalhos e rodapés; confere a quantidade do rodapé."""
    nome = caminho.name
    linhas = [x.rstrip("\r") for x in decodificar(caminho.read_bytes()).split("\n")]
    layout = identificar_layout(linhas)
    if layout is None:
        raise ValueError(f"{nome}: layout não reconhecido")

    registros: list[RegistroBruto] = []
    declarados: int | None = None
    for numero, linha in enumerate(linhas, start=1):
        if not linha.strip():
            continue
        if rodape := RE_RODAPE.fullmatch(linha.rstrip()):
            declarados = int(rodape.group(1) or rodape.group(2))
        elif layout == "txt_largura_fixa":
            registros.append(_ler_largura_fixa(linha, nome, numero))
        elif layout == "txt_pipe":
            registros.append(
                _ler_delimitado(linha, "|", ORDEM_PIPE, nome, numero, layout)
            )
        elif not linha.startswith("protocolo;"):
            registros.append(_ler_delimitado(linha, ";", CAMPOS, nome, numero, layout))

    if declarados is not None and declarados != len(registros):
        raise ValueError(
            f"{nome}: rodapé declara {declarados} registros, lidos {len(registros)}"
        )
    return registros
