"""Normalização, elegibilidade e tabela única, com dados inventados."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

from nextai.parsers import gravar_parquet, montar_tabela, resumir
from nextai.parsers import normalizacao as norm

REFERENCIA = date(2026, 12, 14)
CENTROS = frozenset({"CC-RH-01", "CC-FIN-02"})
# Montados em tempo de execução para não existir conta nem código de barras no código.
CONTA = f"{0:03d}/{0:04d}/{12345:05d}-6"
BARRAS = "7" * 47
CNPJ = "11.111.111/0001-11"
CNPJ_FORA = "22.222.222/0001-22"


@pytest.mark.parametrize(
    ("entrada", "data", "codigos"),
    [
        ("2026-02-01", date(2026, 2, 1), []),
        ("01/02/26", date(2026, 2, 1), []),
        ("01-fev-2026", date(2026, 2, 1), []),
        ("20260201", date(2026, 2, 1), []),
        (46054, date(2026, 2, 1), []),
        ("30/02/2026", None, ["data_invalida"]),
        ("", None, ["data_vazia"]),
        ("2027-02-01", date(2027, 2, 1), ["data_no_futuro"]),
        ("2016-02-01", date(2016, 2, 1), ["data_fora_de_2026"]),
    ],
)
def test_datas(entrada, data, codigos):
    assert norm.normalizar_data(entrada, REFERENCIA) == (data, codigos)


@pytest.mark.parametrize(
    ("entrada", "layout", "valor", "codigos"),
    [
        ("R$ 1.234,56", "excel", "1234.56", []),
        ("1234.5", "xml_v1", "1234.50", []),
        (1234.56, "excel", "1234.56", []),
        ("0000000001050", "txt_largura_fixa", "10.50", []),
        ("-10,00", "xml_v2", "-10.00", ["valor_negativo"]),
        ("0,00", "xml_v2", "0.00", ["valor_zero"]),
        ("", "xml_v2", None, ["valor_vazio"]),
        ("1,234.56", "xml_v2", None, ["valor_ilegivel"]),
        (10.005, "excel", None, ["valor_ilegivel"]),
    ],
)
def test_valores(entrada, layout, valor, codigos):
    esperado = None if valor is None else Decimal(valor)
    assert norm.normalizar_valor(entrada, layout) == (esperado, codigos)


@pytest.mark.parametrize(
    ("entrada", "cnpj", "codigos"),
    [
        (CNPJ, "11111111000111", []),
        ("11.111.111/ 0001-11", "11111111000111", ["cnpj_com_espaco"]),
        ("11.111.111/OOO1-11", "11111111000111", ["cnpj_com_letra_o"]),
        ("11.111.111/0001-1", None, ["cnpj_incompleto"]),
    ],
)
def test_cnpj(entrada, cnpj, codigos):
    assert norm.normalizar_cnpj(entrada, "xml_v1") == (cnpj, codigos)


@pytest.mark.parametrize(
    ("entrada", "centro", "codigos"),
    [
        ("CC-RH-01", "CC-RH-01", []),
        ("ccrh01", "CC-RH-01", ["centro_custo_grafia_variante"]),
        ("RH-01", "CC-RH-01", ["centro_custo_grafia_variante"]),
        ("CC-FIN-97", "CC-FIN-97", ["centro_custo_inexistente"]),
    ],
)
def test_centro_de_custo(entrada, centro, codigos):
    assert norm.normalizar_centro(entrada, CENTROS) == (centro, codigos)


def test_codigo_de_barras_nao_vai_para_a_coluna_normalizada():
    assert norm.normalizar_conta(f"BOL:{BARRAS}", "xml_v1") == (None, [])
    assert norm.normalizar_conta(CONTA, "xml_v1") == (CONTA, [])


def _xml(protocolo, valor, cnpj=CNPJ, nome="Empresa Teste Ltda"):
    return (
        f'<Registro protocolo="{protocolo}" data="01/02/2026" vlr="{valor}" forma="Pix">'
        f'<Fav cnpj="{cnpj}">{nome}</Fav><CC>RH-01</CC>'
        f'<Conta b="000" a="0000" c="12345-6"/></Registro>'
    )


def _base_sintetica(base: Path) -> Path:
    cadastros = openpyxl.Workbook()
    centros = cadastros.active
    centros.title = "centros_de_custo"
    for linha in (["centro"], ["CC-RH-01"]):
        centros.append(linha)
    fornecedores = cadastros.create_sheet("fornecedores")
    fornecedores.append(["razao_social", "cnpj", "cc"])
    fornecedores.append(["Empresa Teste Ltda", CNPJ, "CC-RH-01"])
    cadastros.save(base / "centros_de_custo.xlsx")

    for pasta in ("xml", "txt", "excel"):
        (base / "comprovantes" / pasta).mkdir(parents=True)

    registros = [
        _xml("PAG-2026-000001", "10,00"),
        _xml("", "10,00"),
        _xml("PAG-2026-000002", "-10,00"),
        _xml("PAG-2026-000003", "", cnpj=CNPJ_FORA, nome="Outra Coisa"),
        '<Registro protocolo="PAG-2026-000004" data="0',
    ]
    (base / "comprovantes/xml/a.xml").write_text(
        "<Lote>\n" + "\n".join(registros), encoding="utf-8"
    )
    (base / "comprovantes/txt/a.txt").write_text(
        f"01/02/2026|Empresa Teste|{CNPJ}|10,00|PIX|CC-RH-01|PAG-2026-000005|1|{CONTA}\n",
        encoding="utf-8",
    )
    livro = openpyxl.Workbook()
    aba = livro.active
    aba.append(
        ["ID", "Data", "Valor", "Favorecido", "CNPJ", "C. Custo", "Forma"]
        + ["Conta Destino", "Via"]
    )
    aba.append(
        ["PAG-2026-000006", "01/02/2026", 10.5, "Empresa Tseta Ltda", CNPJ]
        + ["CC-RH-01", "PIX", CONTA, "2ª via"]
    )
    # Nome decomposto (NFD), como o macOS pode guardar.
    livro.save(base / "comprovantes/excel/cópia.xlsx")
    return base


def test_tabela_une_formatos_preserva_originais_e_marca_elegibilidade(tmp_path):
    tabela = montar_tabela(_base_sintetica(tmp_path))
    linhas = tabela.to_dict("records")
    xml, sem_protocolo, negativo, sem_valor, truncado, txt, excel = linhas

    assert resumir(tabela)["por_formato"] == {"xml": 5, "txt": 1, "excel": 1}
    assert [x["elegivel_envio"] for x in linhas] == [
        True,  # normal
        False,  # D-010: sem protocolo
        False,  # D-013: valor negativo
        True,  # D-014: valor vazio fica para a decisão sobre o pagamento
        False,  # truncado
        True,
        True,
    ]
    assert (xml["centro_custo"], xml["centro_custo_original"]) == ("CC-RH-01", "RH-01")
    assert (xml["forma"], xml["forma_original"], xml["via"]) == ("PIX", "Pix", 1)
    assert xml["cnpj"] == "11111111000111"
    assert "cnpj_fora_do_cadastro" in sem_valor["defeitos"]
    assert sem_valor["valor"] is None
    assert truncado["incompleto"]
    assert "favorecido_sem_sufixo_societario" in txt["defeitos"]
    assert "favorecido_grafia_diferente" in excel["defeitos"]
    assert excel["favorecido_original"] == "Empresa Tseta Ltda"
    assert excel["arquivo"] == "cópia.xlsx"
    assert (excel["via"], excel["aba"], excel["linha"]) == (2, "Sheet", 2)
    assert "protocolo_vazio" in sem_protocolo["defeitos"]
    assert "valor_negativo" in negativo["defeitos"]


def test_parquet_mantem_tipos(tmp_path):
    pq = pytest.importorskip("pyarrow.parquet")
    saida = tmp_path / "saida" / "comprovantes.parquet"
    gravar_parquet(montar_tabela(_base_sintetica(tmp_path)), saida)
    lida = pq.read_table(saida)
    assert lida.num_rows == 7
    assert str(lida.schema.field("valor").type) == "decimal128(14, 2)"
    assert lida.column("data")[0].as_py() == date(2026, 2, 1)
