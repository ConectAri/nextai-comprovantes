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
class Cadastros:
    nome_por_cnpj: dict[str, str]  # chave: só os dígitos do CNPJ
    centros: frozenset[str]
    centro_padrao_por_cnpj: dict[str, str] = field(default_factory=dict)


def ler_cadastros(base: Path) -> Cadastros:
    livro = openpyxl.load_workbook(base / ARQUIVO_DE_CADASTROS, data_only=True)
    centros = frozenset(
        str(linha[0])
        for linha in livro["centros_de_custo"].iter_rows(min_row=2, values_only=True)
        if linha[0]
    )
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
