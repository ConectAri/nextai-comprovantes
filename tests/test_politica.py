"""Uma regra por teste, mais a permissão, com centros de custo inventados."""

from datetime import date

import openpyxl
import pytest

from nextai import politica as r
from nextai.cadastros import Cadastros, CentroDeCusto, ler_cadastros, ler_restricao

CENTROS = {
    "CC-TI-01": CentroDeCusto("Tech"),
    "CC-FIN-01": CentroDeCusto("Finanças"),
    "CC-RH-02": CentroDeCusto("RH", frozenset({"RH", "Finanças"})),
    "CC-TI-09": CentroDeCusto("Tech", frozenset({"Tech", "Jurídico"})),  # restrito
    "CC-SEM-01": CentroDeCusto(""),  # cadastro sem área dona
}
AREAS = ("Tech", "Finanças", "RH", "Jurídico", "Marketing", None)
STATUS = ("unico", "multiplos", "nenhum", "sem_informacao_minima")


def caso(status="unico", area="Tech", **campos) -> r.Caso:
    return r.Caso(area, status, **campos)


# ---------------------------------------------------------------- regras 1 a 6


@pytest.mark.parametrize(
    ("area", "acao"),
    [("RH", r.ENVIAR), ("Finanças", r.ENVIAR), ("Tech", r.ESCALAR)],
)
def test_regra_1_folha_so_para_rh_ou_financas(area, acao):
    v = r.permissao_e_envio(caso(area=area, centro="CC-RH-02"), CENTROS)

    assert (v.acao, v.regra) == (acao, "regra_1")


def test_regra_2_so_a_area_dona_recebe():
    dono = r.permissao_e_envio(caso(centro="CC-TI-01"), CENTROS)
    outro = r.permissao_e_envio(caso(area="Finanças", centro="CC-TI-01"), CENTROS)

    assert (dono.acao, dono.regra) == (r.ENVIAR, "regra_2")
    assert (outro.acao, outro.regra) == (r.ESCALAR, "regra_2")
    assert "pertence a Tech" in outro.justificativa


def test_regra_3_varios_pagamentos_pergunta_o_que_falta():
    um_caso = caso("multiplos", centros_candidatos=("CC-TI-01",), falta="a data")

    v = r.regra_3_mais_de_um_pagamento(um_caso, CENTROS)

    assert (v.acao, v.regra, v.falta) == (r.PEDIR, "regra_3", "a data")


def test_regra_5_sem_comprovante_escala():
    v = r.regra_5_sem_comprovante(caso("nenhum"), CENTROS)

    assert (v.acao, v.regra) == (r.ESCALAR, "regra_5")


def test_regra_6_sem_informacao_minima_pergunta():
    um_caso = caso("sem_informacao_minima", falta="a data ou o valor")

    v = r.regra_6_informacao_minima(um_caso, CENTROS)

    assert (v.acao, v.regra, v.falta) == (r.PEDIR, "regra_6", "a data ou o valor")


# regra 4: ver test_mascaramento.py


# ---------------------------------------------------------------- permissão


def test_centro_restrito_so_libera_quem_e_dona_e_esta_na_lista():
    assert r.areas_permitidas("CC-TI-09", CENTROS) == {"Tech"}
    assert not r.pode_receber("Jurídico", "CC-TI-09", CENTROS)


@pytest.mark.parametrize("centro", [None, "CC-NAO-EXISTE", "CC-SEM-01"])
def test_centro_em_duvida_nao_libera_ninguem(centro):
    assert r.areas_permitidas(centro, CENTROS) == frozenset()


@pytest.mark.parametrize("status", STATUS)
def test_solicitante_fora_do_cadastro_sempre_e_escalado(status):
    um_caso = caso(status, area=None, centro="CC-TI-01", falta="a data")

    v = r.solicitante_fora_do_cadastro(um_caso, CENTROS)

    assert v.acao == r.ESCALAR


def test_o_que_falta_depende_do_que_o_pedido_ja_tem():
    dia, mes = date(2026, 3, 10), (date(2026, 3, 1), date(2026, 3, 31))

    def falta(datas=(None, None), valores=(None, None)):
        pedido = {
            "data_mencionada_min": datas[0],
            "data_mencionada_max": datas[1],
            "valor_mencionado_min": valores[0],
            "valor_mencionado_max": valores[1],
        }
        return r.falta_no_pedido(pedido, sem_minimo=False, fornecedor_certo=True)

    assert falta((dia, dia)) == "o valor exato do pagamento"
    assert falta(valores=(10, 10)) == "a data do pagamento"
    assert falta(mes) == "a data exata ou o valor do pagamento"
    assert falta((dia, dia), (9, 11)) == "o valor exato do pagamento"
    assert falta((dia, dia), (10, 10)) == ""
    sem_nada = r.falta_no_pedido({}, sem_minimo=True, fornecedor_certo=False)
    assert sem_nada.startswith("a razão social ou o CNPJ")


# ---------------------------------------------------------------- cadastro


def test_restricao_lida_do_cadastro():
    assert ler_restricao("não") is None
    assert ler_restricao("sim (RH e Finanças)") == {"RH", "Finanças"}
    assert ler_restricao("sim") == frozenset()  # restrito sem lista: ninguém


def test_cadastro_traz_area_dona_e_restricao(tmp_path):
    livro = openpyxl.Workbook()
    livro.active.title = "centros_de_custo"
    livro.active.append(["codigo", "descricao", "area_dona", "restrito"])
    livro.active.append(["CC-X-01", "Teste", "Tech", "não"])
    livro.active.append(["CC-RH-02", "Folha", "RH", "sim (RH e Finanças)"])
    fornecedores = livro.create_sheet("fornecedores")
    fornecedores.append(["razao_social", "cnpj", "centro_custo_padrao"])
    livro.save(tmp_path / "centros_de_custo.xlsx")

    cadastros = ler_cadastros(tmp_path)

    assert isinstance(cadastros, Cadastros)
    assert cadastros.centros["CC-X-01"] == CentroDeCusto("Tech")
    assert cadastros.centros["CC-RH-02"].areas_restritas == {"RH", "Finanças"}


# ---------------------------------------------------------------- nota do nome (D-021, A)


def test_nota_do_nome_aproximado_vai_no_fim_e_mantem_o_prefixo_e_a_acao():
    veredito = r.Veredito(r.ENVIAR, "regra_2", "Regra 2: pagamento único.")

    sem_a = r.com_nota_do_nome(veredito, caso())
    com_a = r.com_nota_do_nome(veredito, caso(nome_aproximado_por_data_e_valor=True))

    assert sem_a is veredito
    assert (
        com_a.justificativa == f"Regra 2: pagamento único. {r.NOTA_DO_NOME_APROXIMADO}"
    )
    assert (com_a.acao, com_a.regra) == (veredito.acao, veredito.regra)
    assert "aproximado" in r.NOTA_DO_NOME_APROXIMADO
    assert "data e valor" in r.NOTA_DO_NOME_APROXIMADO
