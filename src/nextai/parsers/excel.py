"""Parser dos comprovantes em Excel (três famílias de nomes de coluna)."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from nextai.parsers.comum import CAMPOS, RegistroBruto

LINHAS_PARA_PROCURAR_CABECALHO = 20
COLUNAS = {
    "id": "protocolo",
    "protocolo": "protocolo",
    "data": "data",
    "dt. pagamento": "data",
    "data_pgto": "data",
    "valor": "valor",
    "valor (r$)": "valor",
    "vlr": "valor",
    "favorecido": "favorecido",
    "fornecedor": "favorecido",
    "razao_social": "favorecido",
    "cnpj": "cnpj",
    "cnpj/cpf": "cnpj",
    "centro de custo": "centro_custo",
    "c. custo": "centro_custo",
    "cc": "centro_custo",
    "forma": "forma",
    "meio de pagamento": "forma",
    "tipo": "forma",
    "conta destino": "conta_destino",
    "dados bancários": "conta_destino",
    "destino": "conta_destino",
    "via": "via",
    "emissão": "via",
}


def _texto(celula: object) -> str:
    return "" if celula is None else str(celula).strip()


def _achar_cabecalho(linhas: list[tuple]) -> int | None:
    for indice, linha in enumerate(linhas[:LINHAS_PARA_PROCURAR_CABECALHO]):
        if any(_texto(c).lower() in ("protocolo", "id") for c in linha):
            return indice
    return None


def _ler_aba(aba, arquivo: str) -> list[RegistroBruto]:
    linhas = list(aba.iter_rows(values_only=True))
    cabecalho = _achar_cabecalho(linhas)
    if cabecalho is None:
        if aba.sheet_state == "hidden":  # abas auxiliares, sem registros
            return []
        raise ValueError(f"{arquivo}, aba {aba.title}: cabeçalho não encontrado")

    nomes = [COLUNAS.get(_texto(t).lower()) for t in linhas[cabecalho]]
    if sorted(n for n in nomes if n) != sorted(CAMPOS):
        raise ValueError(f"{arquivo}, aba {aba.title}: colunas não reconhecidas")

    registros = []
    for numero, linha in enumerate(linhas[cabecalho + 1 :], start=cabecalho + 2):
        textos = [_texto(c) for c in linha]
        if not any(textos) or "TOTAL" in (t.upper() for t in textos):
            continue  # linha em branco ou rodapé de soma
        campos = {nome: valor for nome, valor in zip(nomes, linha) if nome}
        registros.append(
            RegistroBruto(arquivo, numero, "excel", "excel", campos, aba=aba.title)
        )
    return registros


def ler_excel(caminho: Path) -> list[RegistroBruto]:
    livro = openpyxl.load_workbook(caminho, data_only=True)
    registros = [
        registro for aba in livro.worksheets for registro in _ler_aba(aba, caminho.name)
    ]
    livro.close()
    return registros
