"""Leitura dos cadastros (centros de custo, fornecedores e solicitantes)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl

ARQUIVO_DE_CADASTROS = "centros_de_custo.xlsx"


@dataclass(frozen=True)
class Solicitante:
    nome: str
    email: str  # em minúsculas
    area: str
    id_slack: str


@dataclass(frozen=True)
class CentroDeCusto:
    area_dona: str  # vazia quando o cadastro não informa: ninguém recebe
    areas_restritas: frozenset[str] | None = None  # None: não é restrito


@dataclass(frozen=True)
class Cadastros:
    nome_por_cnpj: dict[str, str]  # chave: só os dígitos do CNPJ
    centros: dict[str, CentroDeCusto]  # chave: código do centro de custo
    centro_padrao_por_cnpj: dict[str, str] = field(default_factory=dict)


def ler_restricao(valor: object) -> frozenset[str] | None:
    """'não' ou vazio: sem restrição. 'sim (RH e Finanças)': só essas áreas.

    Qualquer outro texto restringe e não libera ninguém.
    """
    texto = str(valor or "").strip()
    if texto.lower() in ("", "não", "nao"):
        return None
    achado = re.fullmatch(r"sim\s*\((.+)\)", texto, re.IGNORECASE)
    if not achado:
        return frozenset()
    areas = re.split(r"\s*,\s*|\s+e\s+", achado.group(1))
    return frozenset(filter(None, map(str.strip, areas)))


def _ler_centros(aba) -> dict[str, CentroDeCusto]:
    """A primeira coluna é o código; as demais são achadas pelo nome."""
    linhas = aba.iter_rows(values_only=True)
    cabecalho = [str(c or "").strip() for c in next(linhas, ())]
    centros = {}
    for linha in linhas:
        if not linha or not linha[0]:
            continue
        campos = dict(zip(cabecalho, linha, strict=False))
        centros[str(linha[0]).strip()] = CentroDeCusto(
            str(campos.get("area_dona") or "").strip(),
            ler_restricao(campos.get("restrito")),
        )
    return centros


def ler_cadastros(base: Path) -> Cadastros:
    livro = openpyxl.load_workbook(base / ARQUIVO_DE_CADASTROS, data_only=True)
    centros = _ler_centros(livro["centros_de_custo"])
    nomes: dict[str, str] = {}
    padrao: dict[str, str] = {}
    for razao, cnpj, *resto in livro["fornecedores"].iter_rows(
        min_row=2, values_only=True
    ):
        if not cnpj:
            continue
        chave = re.sub(r"\D", "", str(cnpj))
        nomes[chave] = str(razao)
        if resto and resto[0]:
            padrao[chave] = str(resto[0]).strip()
    livro.close()
    return Cadastros(nomes, centros, padrao)


def ler_solicitantes(base: Path) -> tuple[Solicitante, ...]:
    livro = openpyxl.load_workbook(base / ARQUIVO_DE_CADASTROS, data_only=True)
    linhas = livro["solicitantes"].iter_rows(min_row=2, values_only=True)
    solicitantes = tuple(
        Solicitante(nome.strip(), email.strip().lower(), area.strip(), id_slack.strip())
        for nome, email, area, id_slack, *_ in linhas
        if nome
    )
    livro.close()
    return solicitantes
