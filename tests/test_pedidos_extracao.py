"""Extração de campos, com frases e fornecedores inventados."""

from datetime import date
from decimal import Decimal

import pytest

from nextai.pedidos.extracao import extrair

PEDIDO = date(2026, 11, 16)  # uma segunda-feira


def _faixa(minimo, maximo=None):
    return Decimal(minimo), Decimal(maximo or minimo)


@pytest.mark.parametrize(
    ("texto", "fornecedor"),
    [
        ("Oi! Qual o comprovante da Alfa & Beta S.A.?", "Alfa & Beta S.A."),
        ("Preciso do comprovante da Alfa Ltda (R$ 10,00) para a prestação.", None),
        ("consegue o comprovante daquele pagamento de 10,00 pra Alfa Ltda?", None),
        ("comprovante do pagamento da Alfa Ltda de maio.", None),
        ("comprovante do pix para Alfa Ltda do 09/01? O valor foi 10,00.", None),
        ("comprovante do pagamento de 10,00 para a Alfa Ltda, feito em 6/05.", None),
        ("comprovante do pagamento da Alfa Ltda que saiu ontem.", None),
        ("comprovante da Alfa Ltda paga em 6 de maio? Foi cerca de R$ 1,0 mil.", None),
        ("comprovante do fornecedor Alfa Ltda, é urgente.", None),
        ("comprovante da Alfa Ltda referente a março?", None),
        ("Sou do RH. Comprovante da Alfa Ltda. Obrigada", None),
        ("comprovante da Alfa S.A. Obrigada", "Alfa S.A."),
    ],
)
def test_fornecedor_como_escrito(texto, fornecedor):
    achado = extrair(texto, PEDIDO, frozenset({"RH"}))
    assert achado.fornecedor_original == (fornecedor or "Alfa Ltda")
    assert "numero_nao_extraido" not in achado.defeitos


@pytest.mark.parametrize(
    ("texto", "faixa", "aproximado"),
    [
        ("paguei R$ 1.234,56", _faixa("1234.56"), False),
        ("(797,48)", _faixa("797.48"), False),
        ("uns R$ 15,4 mil", _faixa("15350", "15450"), True),
        ("cerca de R$ 3 mil", _faixa("2500", "3500"), True),
    ],
)
def test_valor_exato_ou_faixa(texto, faixa, aproximado):
    achado = extrair(texto, PEDIDO)
    assert (achado.valor_min, achado.valor_max) == faixa
    assert achado.valor_aproximado is aproximado


@pytest.mark.parametrize(
    ("texto", "inicio", "fim", "tipo"),
    [
        ("em 2026-05-07", date(2026, 5, 7), date(2026, 5, 7), "dia"),
        ("em 07/05/26", date(2026, 5, 7), date(2026, 5, 7), "dia"),
        ("do 16/10", date(2026, 10, 16), date(2026, 10, 16), "dia_sem_ano"),
        ("do 20/12", date(2025, 12, 20), date(2025, 12, 20), "dia_sem_ano"),
        ("em 5 de janeiro", date(2026, 1, 5), date(2026, 1, 5), "dia_sem_ano"),
        ("que saiu ontem", date(2026, 11, 15), date(2026, 11, 15), "relativa"),
        ("de fevereiro", date(2026, 2, 1), date(2026, 2, 28), "mes"),
        ("referente a dezembro", date(2025, 12, 1), date(2025, 12, 31), "mes"),
        ("da folha de 07/2026", date(2026, 7, 1), date(2026, 7, 31), "competencia"),
    ],
)
def test_datas(texto, inicio, fim, tipo):
    achado = extrair(texto, PEDIDO)
    assert (achado.data_min, achado.data_max, achado.data_tipo) == (inicio, fim, tipo)


@pytest.mark.parametrize(
    ("texto", "defeito"),
    [
        ("em 30/02", "data_invalida"),
        ("da semana passada", "data_relativa_nao_suportada"),
        ("de 10/05 ou 11/05", "varias_datas"),
        ("de 10,00 ou 12,00", "varios_valores"),
        ("comprovante da Alfa Ltda, não da Beta Ltda?", "varios_fornecedores"),
        ("comprovante daquele fornecedor", "fornecedor_nao_extraido"),
        ("comprovante da nota 12345", "numero_nao_extraido"),
    ],
)
def test_o_que_nao_da_para_extrair_fica_marcado(texto, defeito):
    achado = extrair(texto, PEDIDO)
    assert defeito in achado.defeitos
    if defeito.startswith("varios_"):
        assert achado.fornecedor is None or achado.valor_min is None


def test_folha_nao_vira_fornecedor_e_forma_e_reconhecida():
    achado = extrair("comprovante do ted da folha de julho", PEDIDO)
    assert achado.menciona_folha and achado.fornecedor is None
    assert (achado.forma, achado.forma_original) == ("TED", "ted")
    assert "fornecedor_nao_extraido" not in achado.defeitos


def test_area_escrita_no_texto_nao_vira_fornecedor():
    achado = extrair("Sou do RH. Comprovante da Alfa Ltda?", PEDIDO, frozenset({"RH"}))
    assert achado.fornecedor == "ALFA LTDA"
