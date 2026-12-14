"""Testes do perfilador com dados inventados (nada copiado da base)."""

import importlib.util
import sys
from pathlib import Path

import openpyxl
import pytest

CAMINHO = Path(__file__).parents[1] / "scripts" / "perfilar_base.py"
spec = importlib.util.spec_from_file_location("perfilar_base", CAMINHO)
perfil = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = perfil
spec.loader.exec_module(perfil)

# Montados em tempo de execução para não existir conta nem código de barras no código.
CONTA = f"{0:03d}/{0:04d}/{12345:05d}-6"
BARRAS = "7" * 47
CNPJ = "00.000.000/0000-00"


def test_mascaramento_mantem_no_maximo_4_digitos_e_omite_codigo_de_barras():
    assert perfil.mascarar_conta(CONTA) == "***/****/**345-6"
    assert perfil.mascarar_conta(f"BOL:{BARRAS}") == "[código de barras omitido]"
    mascarado = perfil.mascarar_texto(f"x;{CONTA};BOL:{BARRAS};BOL:{BARRAS[:9]}")
    assert "7777" not in mascarado
    assert "12345" not in mascarado


@pytest.mark.parametrize("vazamento", [CONTA, BARRAS])
def test_trava_impede_gravar_dado_bancario_completo(vazamento):
    with pytest.raises(ValueError):
        perfil.verificar_sem_vazamento(f"texto {vazamento}")


def test_recupera_data_colada_no_valor_sem_confundir_o_ano():
    partes = ["PAG-2026-000001", "02/04/261234,56", "Empresa Teste", CNPJ]
    partes += ["CC-RH-01", "PIX", CONTA, "1"]
    candidatos = perfil.separar_colados(partes, perfil.CAMPOS)
    assert [c[1:3] for c in candidatos] == [["02/04/26", "1234,56"]]


def test_txt_nao_conta_rodape_como_registro(tmp_path):
    linha = (
        f"01/02/2026|Empresa Teste|{CNPJ}|10,00|PIX|CC-RH-01|PAG-2026-000001|1|{CONTA}"
    )
    arquivo = tmp_path / "a.txt"
    arquivo.write_text(f"{linha}\n\nTOTAL|1|10.00\n", encoding="utf-8")
    info, registros = perfil.ler_txt(arquivo, perfil.Coletor())
    assert len(registros) == 1
    assert info["rodape"] == {"quantidade": 1, "soma": "10.00"}


def test_excel_reconhece_cabecalho_fora_da_linha_1_e_nomes_alternativos(tmp_path):
    livro = openpyxl.Workbook()
    aba = livro.active
    aba.append(["Relatório"])
    colunas = ["protocolo", "data_pgto", "vlr", "razao_social", "cnpj", "cc"]
    aba.append([*colunas, "tipo", "destino", "via"])
    aba.append(
        ["PAG-2026-000001", "01/02/2026", 10.0, "Empresa Teste", CNPJ, "CC-RH-01"]
    )
    aba.append(["TOTAL", None, 10.0])
    livro.save(tmp_path / "a.xlsx")
    coletor = perfil.Coletor()
    _, registros = perfil.ler_excel(tmp_path / "a.xlsx", coletor)
    assert [r.campos["favorecido"] for r in registros] == ["Empresa Teste"]
    assert "excel_coluna_nao_reconhecida" not in coletor.itens


def test_xml_quebrado_ainda_gera_os_registros(tmp_path):
    registro = (
        '<Registro protocolo="PAG-2026-000001" data="01/02/2026" vlr="10,00" forma="PIX">'
        f'<Fav cnpj="{CNPJ}">A & B</Fav><CC>CC-RH-01</Registro>'
    )
    arquivo = tmp_path / "a.xml"
    arquivo.write_text(f"<Lote>\n{registro}\n</Lote>\n", encoding="utf-8")
    coletor = perfil.Coletor()
    info, registros = perfil.ler_xml(arquivo, coletor)
    assert info["mal_formado"]
    assert registros[0].campos["favorecido"] == "A & B"
    assert registros[0].campos["centro_custo"] == "CC-RH-01"
    assert {"xml_e_comercial_sem_escape", "xml_tag_sem_fechamento"} <= set(
        coletor.itens
    )
