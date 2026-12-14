"""Parser Excel com dados inventados."""

from datetime import datetime

import openpyxl
import pytest

from nextai.parsers.excel import ler_excel

COLUNAS = [
    "protocolo",
    "data_pgto",
    "vlr",
    "razao_social",
    "cnpj",
    "cc",
    "tipo",
    "destino",
    "via",
]
LINHA = [
    "PAG-2026-000001",
    datetime(2026, 2, 1),
    10.0,
    "Empresa Teste",
    "11.111.111/0001-11",
    "CC-RH-01",
    "PIX",
    None,
    1,
]


def _gravar(pasta, colunas):
    livro = openpyxl.Workbook()
    aba = livro.active
    aba.title = "Fev-26"
    for linha in (["Relatório"], colunas, LINHA, [], ["TOTAL", None, 10.0]):
        aba.append(linha)
    oculta = livro.create_sheet("aux")
    oculta.append(["forma", "codigo"])
    oculta.sheet_state = "hidden"
    livro.save(pasta / "a.xlsx")
    return pasta / "a.xlsx"


def test_acha_o_cabecalho_e_ignora_branco_total_e_aba_oculta(tmp_path):
    (registro,) = ler_excel(_gravar(tmp_path, COLUNAS))
    assert (registro.aba, registro.linha) == ("Fev-26", 3)
    assert registro.campos["favorecido"] == "Empresa Teste"
    assert registro.campos["data"] == datetime(2026, 2, 1)
    assert registro.campos["valor"] == 10


def test_coluna_desconhecida_interrompe_a_leitura(tmp_path):
    colunas = [*COLUNAS[:-1], "coluna nova"]
    with pytest.raises(ValueError, match="colunas não reconhecidas"):
        ler_excel(_gravar(tmp_path, colunas))
