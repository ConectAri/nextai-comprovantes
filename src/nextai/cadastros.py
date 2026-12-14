"""Leitura dos cadastros (centros de custo, fornecedores e solicitantes)."""

from __future__ import annotations

import re
from dataclasses import dataclass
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


def ler_cadastros(base: Path) -> Cadastros:
    livro = openpyxl.load_workbook(base / ARQUIVO_DE_CADASTROS, data_only=True)
    centros = frozenset(
        str(linha[0])
        for linha in livro["centros_de_custo"].iter_rows(min_row=2, values_only=True)
        if linha[0]
    )
    nomes = {
        re.sub(r"\D", "", str(cnpj)): str(razao)
        for razao, cnpj, *_ in livro["fornecedores"].iter_rows(
            min_row=2, values_only=True
        )
        if cnpj
    }
    livro.close()
    return Cadastros(nomes, centros)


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
