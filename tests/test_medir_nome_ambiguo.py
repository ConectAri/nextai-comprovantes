"""Testes do script que remede a D-021, com fornecedores e pagamentos inventados."""

import importlib.util
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from nextai.cadastros import Cadastros, CentroDeCusto

CAMINHO = Path(__file__).parents[1] / "scripts" / "medir_nome_ambiguo.py"
spec = importlib.util.spec_from_file_location("medir_nome_ambiguo", CAMINHO)
medir = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = medir
spec.loader.exec_module(medir)

ZYXO_A, ZYXO_B = "10000000000101", "10000000000202"  # nomes parecidos (94,7)
DELTA_A, DELTA_B = "10000000000303", "10000000000404"  # nomes parecidos (97,7)
ALFA, BETA, GAMA = "10000000000505", "10000000000606", "10000000000707"
# Três nomes parecidos (97,6 e 97,4 entre si): sem o ETA_A, a regra de antes fica
# ambígua e é a alternativa A que escolheria o ETA_B.
ETA_A, ETA_B, ETA_C = "10000000000808", "10000000000909", "10000000001010"
DE_FORA = "10000000001111"  # nome pago fora do cadastro

CADASTROS = Cadastros(
    {
        ZYXO_A: "Zyxo Logística Ltda",
        ZYXO_B: "Zyxo Logistics Ltda",
        DELTA_A: "Delta Engenharia Ltda",
        DELTA_B: "Delta Engenharias Ltda",
        ALFA: "Alfa Serviços Ltda",
        BETA: "Beta Transportes S.A.",
        GAMA: "Gama Comercial Ltda",
        ETA_A: "Eta Consultoria Ltda",
        ETA_B: "Eta Consultorias Ltda",
        ETA_C: "Eta Consultoria Ltd",
    },
    {"CC-TI-01": CentroDeCusto("Tech")},
)


def comprovante(protocolo, cnpj, dia, valor, favorecido=None) -> dict:
    return {
        "protocolo": protocolo,
        "data": dia,
        "valor": Decimal(valor) if valor else None,
        "cnpj": cnpj,
        "favorecido": favorecido or CADASTROS.nome_por_cnpj[cnpj].upper(),
        "centro_custo": "CC-TI-01",
        "forma": "PIX",
        "via": 1,
        "arquivo": "lote_sintetico.xml",
        "aba": None,
        "linha": 1,
        "elegivel_envio": True,
        "defeitos": [],
    }


COMPROVANTES = [
    comprovante("PAG-ZA1", ZYXO_A, date(2026, 3, 10), "1500"),
    comprovante("PAG-ZB1", ZYXO_B, date(2026, 4, 15), "2300"),  # outro dia e valor
    comprovante("PAG-DA1", DELTA_A, date(2026, 5, 5), "800"),
    comprovante("PAG-DB1", DELTA_B, date(2026, 5, 5), "800"),  # igual ao do vizinho
    comprovante("PAG-AL1", ALFA, date(2026, 3, 1), "1000"),
    comprovante("PAG-BE1", BETA, date(2026, 3, 20), "500"),
    comprovante("PAG-BE2", BETA, date(2026, 3, 20), "500"),  # dois pagamentos iguais
    comprovante("PAG-GA1", GAMA, date(2026, 6, 6), "700"),
    comprovante("PAG-GA2", GAMA, None, "700"),  # sem data: não é "data e valor"
    comprovante("PAG-EA1", ETA_A, date(2026, 7, 7), "900"),
    comprovante("PAG-EB1", ETA_B, date(2026, 7, 7), "900"),  # igual ao do certo
]


def pedido(numero, fornecedor, dia=None, valor=None, periodo=None) -> dict:
    inicio, fim = periodo or (dia, dia)
    return {
        "id_pedido": f"PED-{numero}",
        "fornecedor_mencionado": fornecedor,
        "data_mencionada_min": inicio,
        "data_mencionada_max": fim,
        "valor_mencionado_min": Decimal(valor) if valor else None,
        "valor_mencionado_max": Decimal(valor) if valor else None,
        "menciona_folha": False,
        "defeitos": [],
    }


PEDIDOS = [
    # Nome exato, um pagamento com data e valor; o vizinho não tem pagamento igual.
    pedido(1, "Zyxo Logística Ltda", date(2026, 3, 10), "1500"),
    # Nome exato; o vizinho tem pagamento igual: sem o certo, A, B e a atual erram.
    pedido(2, "Delta Engenharia Ltda", date(2026, 5, 5), "800"),
    # Nome exato, sem vizinho.
    pedido(3, "Alfa Serviços Ltda", date(2026, 3, 1), "1000"),
    # Período em vez de dia: só a leitura nova testa.
    pedido(
        4,
        "Alfa Serviços Ltda",
        valor="1000",
        periodo=(date(2026, 3, 1), date(2026, 3, 31)),
    ),
    # Dois pagamentos iguais: nenhuma leitura testa.
    pedido(5, "Beta Transportes S.A.", date(2026, 3, 20), "500"),
    # A busca vê dois candidatos, mas só um tem data e valor: só a leitura nova testa.
    pedido(6, "Gama Comercial Ltda", date(2026, 6, 6), "700"),
    # Sem data: nenhuma leitura testa.
    pedido(7, "Alfa Serviços Ltda", valor="1000"),
    # Nome com erro, ambíguo entre os dois Zyxo; só um tem pagamento compatível.
    pedido(8, "Zyxo Logistica Ltd", date(2026, 3, 10), "1500"),
    # Nome com erro, ambíguo entre os dois Delta; nenhum tem pagamento compatível.
    pedido(9, "Delta Engenhari Ltda", date(2026, 1, 1), "9"),
    # Nome exato; sem o certo, a regra de antes fica ambígua e só a A escolheria o ETA_B.
    pedido(10, "Eta Consultoria Ltda", date(2026, 7, 7), "900"),
]


@pytest.fixture(scope="module")
def obtido() -> dict[str, int]:
    return medir.medir(PEDIDOS, COMPROVANTES, CADASTROS)


def test_conta_o_nome_ambiguo_pela_regra_de_antes_da_a(obtido):
    # Os pedidos 8 e 9; a busca real já resolve o 8 pela A, e a medição ainda o conta.
    assert obtido["ambiguos"] == 2
    assert obtido["ambiguos_um_pagamento"] == 1


def test_conta_o_que_cada_alternativa_resolveria(obtido):
    assert obtido["resolvidos_a"] == 1  # só o Zyxo com pagamento compatível
    assert obtido["resolvidos_b"] == 0  # a margem entre os dois nomes é menor que 10


def test_a_reimplementacao_da_a_e_a_busca_real_resolvem_o_mesmo(obtido):
    assert obtido["resolvidos_a_busca"] == obtido["resolvidos_a"] == 1


def test_leitura_anterior_exige_status_unico_e_dia_exato(obtido):
    assert obtido["risco_anterior_pedidos"] == 4  # pedidos 1, 2, 3 e 10
    assert obtido["risco_anterior_com_vizinho"] == 3  # Zyxo, Delta e Eta têm vizinho


def test_leitura_nova_exige_um_unico_pagamento_com_data_e_valor(obtido):
    assert obtido["risco_nova_pedidos"] == 6  # pedidos 1, 2, 3, 4, 6 e 10
    assert obtido["risco_nova_com_vizinho"] == 3


def test_so_o_vizinho_com_pagamento_igual_gera_erro_nas_duas_leituras(obtido):
    # Delta: o vizinho é único, então a regra de antes já o aceita (e A e B também).
    # Eta: dois vizinhos, a regra de antes pergunta e só a A (e a busca real) escolhem.
    for leitura in ("anterior", "nova"):
        assert obtido[f"risco_{leitura}_erros_a"] == 2
        assert (
            obtido[f"risco_{leitura}_erros_b"] == 1
        )  # a margem entre os Eta é pequena
        assert obtido[f"risco_{leitura}_erros_busca"] == 2  # Delta e Eta
        assert obtido[f"risco_{leitura}_erros_antes"] == 1  # só o Delta


def test_o_resultado_traz_todas_as_chaves_esperadas(obtido):
    for chave in medir.ESPERADO:
        assert chave in obtido
    for leitura in medir.LEITURAS:
        for medida in medir.MEDIDAS_DO_RISCO:
            assert f"risco_{leitura}_{medida}" in obtido


def test_a_busca_real_conta_o_que_a_a_faz_de_errado_e_a_regra_de_antes_nao(obtido):
    # Sem o certo, a A escolhe um vizinho no pedido 10; a regra de antes não.
    assert obtido["risco_nova_erros_busca"] > obtido["risco_nova_erros_antes"]


# ---------------------------------------------------------------- A e B isolados


@pytest.fixture(scope="module")
def universo():
    return medir.montar_universo(CADASTROS, COMPROVANTES)


ZYXO_NOME_A, ZYXO_NOME_B = "ZYXO LOGISTICA LTDA", "ZYXO LOGISTICS LTDA"
DELTA_NOME_A, DELTA_NOME_B = "DELTA ENGENHARIA LTDA", "DELTA ENGENHARIAS LTDA"


def test_a_aceita_o_unico_nome_com_pagamento_de_data_e_valor(universo):
    parecidos = [(ZYXO_NOME_A, 97.3), (ZYXO_NOME_B, 91.9)]
    assert medir.alternativa_a(PEDIDOS[7], parecidos, universo) == ZYXO_NOME_A


def test_a_recusa_se_dois_nomes_tem_pagamento_compativel(universo):
    parecidos = [(DELTA_NOME_A, 97.6), (DELTA_NOME_B, 95.2)]
    assert medir.alternativa_a(PEDIDOS[1], parecidos, universo) is None


def test_a_recusa_se_o_unico_nome_tem_dois_pagamentos_compativeis(universo):
    assert (
        medir.alternativa_a(PEDIDOS[4], [("BETA TRANSPORTES SA", 90.0)], universo)
        is None
    )


def test_a_recusa_se_um_nome_de_fora_tem_pagamento_compativel():
    de_fora = comprovante(
        "PAG-FORA1", DE_FORA, date(2026, 3, 10), "1500", "ZYXO LOGISTICA LTD"
    )
    com_fora = medir.montar_universo(CADASTROS, [*COMPROVANTES, de_fora])
    parecidos = [(ZYXO_NOME_A, 97.3), ("ZYXO LOGISTICA LTD", 100.0)]

    assert medir.alternativa_a(PEDIDOS[7], parecidos, com_fora) is None
    # sem o pagamento do nome de fora, a A aceita o do cadastro
    assert medir.alternativa_a(PEDIDOS[7], parecidos[:1], com_fora) == ZYXO_NOME_A


def test_a_ignora_nomes_abaixo_de_85(universo):
    assert medir.alternativa_a(PEDIDOS[7], [(ZYXO_NOME_A, 84.9)], universo) is None


def test_b_aceita_com_margem_de_10_e_um_pagamento(universo):
    parecidos = [(DELTA_NOME_B, 97.0), (DELTA_NOME_A, 86.0)]
    assert medir.alternativa_b(PEDIDOS[1], parecidos, universo) == DELTA_NOME_B


def test_b_recusa_margem_menor_que_10(universo):
    parecidos = [(DELTA_NOME_B, 97.0), (DELTA_NOME_A, 87.5)]
    assert medir.alternativa_b(PEDIDOS[1], parecidos, universo) is None


def test_b_recusa_nota_menor_que_85_e_nome_fora_do_cadastro(universo):
    assert medir.alternativa_b(PEDIDOS[1], [(DELTA_NOME_B, 84.9)], universo) is None
    assert (
        medir.alternativa_b(PEDIDOS[1], [("FORNECEDOR DE FORA", 99.0)], universo)
        is None
    )


def test_b_recusa_dois_pagamentos_compativeis(universo):
    assert (
        medir.alternativa_b(PEDIDOS[4], [("BETA TRANSPORTES SA", 99.0)], universo)
        is None
    )


# ---------------------------------------------------------------- saída


def completo(**diferentes: int) -> dict[str, int]:
    base = {
        f"risco_{leitura}_{m}": 0
        for leitura in medir.LEITURAS
        for m in medir.MEDIDAS_DO_RISCO
    }
    return {**base, **medir.ESPERADO, **diferentes}


def test_diz_reproduz_so_se_todas_as_contagens_esperadas_batem(capsys):
    assert medir.imprimir(completo(), 7800) is True
    saida = capsys.readouterr().out
    assert "resultado: reproduz" in saida
    assert "remedido" not in saida


def test_diz_remedido_e_a_diferenca_se_alguma_contagem_muda(capsys):
    assert medir.imprimir(completo(risco_nova_pedidos=2071), 7800) is False
    saida = capsys.readouterr().out
    assert "resultado: remedido" in saida
    assert "diferença -2" in saida
    assert "reproduz" not in saida


def test_a_saida_so_tem_agregados(obtido, capsys):
    medir.imprimir(obtido, len(PEDIDOS))
    saida = capsys.readouterr().out
    for nome in ("Zyxo", "Delta", "Alfa", "Beta", "Gama", "PED-", "PAG-"):
        assert nome.lower() not in saida.lower()
    assert not re.search(r"\d{5,}", saida)
