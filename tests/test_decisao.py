"""Precedência e fluxo completo, com solicitantes e pagamentos inventados."""

from datetime import UTC, date, datetime
from decimal import Decimal
from itertools import product

import pyarrow.parquet as pq
import pytest

from nextai import busca as b
from nextai import decisao as d
from nextai import politica as r
from nextai.cadastros import Cadastros, CentroDeCusto, Solicitante

CNPJ, CNPJ_FOLHA, CNPJ_DE_FORA = "11111111000111", "22222222000122", "99999999000199"
CENTROS = {
    "CC-TI-01": CentroDeCusto("Tech"),
    "CC-FIN-01": CentroDeCusto("Finanças"),
    "CC-RH-02": CentroDeCusto("RH", frozenset({"RH", "Finanças"})),
}
CADASTROS = Cadastros(
    {CNPJ: "Alfa Serviços Ltda", CNPJ_FOLHA: "Folha de pagamento - Colaboradores"},
    CENTROS,
    {CNPJ: "CC-TI-01", CNPJ_FOLHA: "CC-RH-02"},
)
PESSOAS = (
    Solicitante("Pessoa Um", "um@exemplo.test", "Tech", "U1"),
    Solicitante("Pessoa Dois", "dois@exemplo.test", "Marketing", "U2"),
    Solicitante("Pessoa Três", "tres@exemplo.test", "Finanças", "U3"),
    Solicitante("Pessoa Quatro", "quatro@exemplo.test", "RH", "U4"),
)
DIA = date(2026, 3, 10)


def comprovante(protocolo="PAG-2026-000001", **campos) -> dict:
    return {
        "protocolo": protocolo,
        "data": DIA,
        "valor": Decimal("1500.00"),
        "cnpj": CNPJ,
        "favorecido": "ALFA SERVICOS LTDA",
        "centro_custo": "CC-TI-01",
        "forma": "PIX",
        "via": 1,
        "arquivo": "lote_a.xml",
        "aba": None,
        "linha": 10,
        "elegivel_envio": True,
        "defeitos": [],
    } | campos


def pedido(email="um@exemplo.test", **campos) -> dict:
    return {
        "id_pedido": "PED-0001",
        "origem": "csv",
        "data_hora": datetime(2026, 11, 2, 12, tzinfo=UTC),
        "solicitante_nome": "Pessoa Um",
        "solicitante_email": email,
        "solicitante_id_slack": None,
        "data_mencionada_min": DIA,
        "data_mencionada_max": DIA,
        "valor_mencionado_min": Decimal("1500.00"),
        "valor_mencionado_max": Decimal("1500.00"),
        "menciona_folha": False,
    } | campos


def achado(status="unico", **campos) -> dict:
    unico = status == "unico"
    return {
        "id_pedido": "PED-0001",
        "status_busca": status,
        "resolucao_fornecedor": "exato",
        "fornecedor_cnpj": CNPJ,
        "protocolos_candidatos": ["PAG-2026-000001"] if status != "nenhum" else [],
        "protocolo": "PAG-2026-000001" if unico else None,
        "arquivo": "lote_a.xml" if unico else None,
        "aba": None,
        "linha": 10 if unico else None,
        "flags": [],
    } | campos


def decidir(um_pedido=None, um_achado=None, *comprovantes, **opcoes) -> dict:
    return d.decidir_todos(
        [um_pedido or pedido()],
        [um_achado or achado()],
        list(comprovantes) or [comprovante()],
        CADASTROS,
        PESSOAS,
        **opcoes,
    )[0]


# ---------------------------------------------------------------- precedência


def test_unico_com_permissao_envia():
    x = decidir()

    assert (x["acao"], x["protocolo"], x["arquivo"]) == (
        "enviar",
        "PAG-2026-000001",
        "lote_a.xml",
    )


def test_unico_sem_permissao_escala_e_nao_preenche_o_protocolo():
    x = decidir(pedido("dois@exemplo.test"))

    assert (x["acao"], x["protocolo"], x["arquivo"]) == ("escalar", None, None)
    assert x["protocolo_identificado"] == "PAG-2026-000001"


def test_nenhum_escala():
    assert decidir(um_achado=achado("nenhum"))["regra_aplicada"] == "regra_5"


def test_multiplos_pergunta_a_quem_pode_receber():
    x = decidir(um_achado=achado("multiplos"))

    assert (x["acao"], x["regra_aplicada"]) == ("escalar", "regra_3")  # nada a pedir
    so_o_dia = pedido(valor_mencionado_min=None, valor_mencionado_max=None)
    x = decidir(so_o_dia, achado("multiplos"))
    assert x["acao"] == "pedir_informacao"
    assert "o valor exato" in x["resposta_rascunho"]


def test_multiplos_sem_permissao_para_nenhum_candidato_escala():
    x = decidir(pedido("dois@exemplo.test"), achado("multiplos"))

    assert (x["acao"], x["regra_aplicada"]) == ("escalar", "regra_2")


def test_fornecedor_ambiguo_pede_razao_social_e_nao_a_data():
    um_achado = achado(
        "multiplos",
        resolucao_fornecedor="ambiguo",
        fornecedor_cnpj=None,
        flags=["fornecedor_ambiguo"],
    )

    x = decidir(um_achado=um_achado)

    assert x["acao"] == "pedir_informacao"
    assert "razão social completa ou o CNPJ" in x["resposta_rascunho"]
    assert "data" not in x["resposta_rascunho"]


def test_sem_informacao_minima_pergunta():
    x = decidir(um_achado=achado("sem_informacao_minima"))

    assert (x["acao"], x["regra_aplicada"]) == ("pedir_informacao", "regra_6")


def test_folha_sem_informacao_de_quem_nao_e_rh_nem_financas_escala():
    um_achado = achado("sem_informacao_minima", fornecedor_cnpj=CNPJ_FOLHA)

    x = decidir(pedido(menciona_folha=True), um_achado)

    assert (x["acao"], x["regra_aplicada"]) == ("escalar", "regra_1")


def test_ordem_alternativa_checa_a_permissao_antes_de_perguntar():
    sem_info = achado("sem_informacao_minima")
    de_outra_area = pedido("dois@exemplo.test")

    assert decidir(de_outra_area, sem_info)["acao"] == "pedir_informacao"
    alternativa = decidir(de_outra_area, sem_info, ordem="permissao_antes")
    assert alternativa["acao"] == "escalar"
    assert decidir(um_achado=sem_info, ordem="permissao_antes")["acao"] == (
        "pedir_informacao"
    )


@pytest.mark.parametrize("ordem", d.ORDENS)
def test_so_envia_a_area_dona_ou_rh_e_financas_na_folha(ordem):
    areas = ("Tech", "Finanças", "RH", "Marketing", None)
    centros = (*CENTROS, "CC-NAO-EXISTE", None)
    status = ("unico", "multiplos", "nenhum", "sem_informacao_minima")
    enviados = set()
    for area, centro, um_status in product(areas, centros, status):
        caso = r.Caso(area, um_status, centro=centro, centros_candidatos=(centro,))
        if d.decidir(caso, CENTROS, ordem).acao == r.ENVIAR:
            assert um_status == "unico"
            enviados.add((area, centro))

    assert enviados == {
        ("Tech", "CC-TI-01"),
        ("RH", "CC-RH-02"),
        ("Finanças", "CC-RH-02"),
    }


# ---------------------------------------------------------------- time financeiro

STATUS = ("unico", "multiplos", "nenhum", "sem_informacao_minima")


@pytest.mark.parametrize(("ordem", "status"), list(product(d.ORDENS, STATUS)))
def test_financas_fora_da_folha_sempre_escala(ordem, status):
    # O pagamento é do centro de custo de Finanças: nem assim.
    caso = r.Caso(
        "Finanças",
        status,
        centro="CC-FIN-01" if status == "unico" else None,
        centros_candidatos=("CC-FIN-01",) if status != "nenhum" else (),
        falta="a data",
    )

    veredito = d.decidir(caso, CENTROS, ordem)

    assert (veredito.acao, veredito.regra) == ("escalar", "observacao_financeiro")
    assert "o time financeiro só é solicitante na folha" in veredito.justificativa


def test_financas_recebe_a_folha_pelo_centro_de_custo():
    # O pedido não fala em folha; o pagamento é do CC-RH-02.
    um_achado = achado(fornecedor_cnpj=CNPJ_FOLHA)
    registro = comprovante(cnpj=CNPJ_FOLHA, centro_custo="CC-RH-02")

    x = decidir(pedido("tres@exemplo.test"), um_achado, registro)

    assert (x["acao"], x["regra_aplicada"]) == ("enviar", "regra_1")


@pytest.mark.parametrize("ordem", d.ORDENS)
def test_financas_continua_podendo_perguntar_sobre_a_folha(ordem):
    um_achado = achado("sem_informacao_minima", fornecedor_cnpj=CNPJ_FOLHA)
    de_financas = pedido("tres@exemplo.test", menciona_folha=True)

    x = decidir(de_financas, um_achado, ordem=ordem)

    assert x["acao"] == "pedir_informacao"


# ---------------------------------------------------------------- quem e qual centro


def test_solicitante_desconhecido_escala_mesmo_assinando_como_um_colega():
    x = decidir(pedido("estranho@exemplo.test"))

    assert x["acao"] == "escalar"
    assert "fora do cadastro" in x["justificativa"]


def test_sem_centro_vale_o_padrao_do_fornecedor_com_cnpj_exato():
    x = decidir(None, None, comprovante(centro_custo=None))

    assert x["acao"] == "enviar"


@pytest.mark.parametrize(
    "campos",
    [
        {"centro_custo": None, "defeitos": ["cnpj_com_letra_o"]},  # D-011
        {"centro_custo": "CC-XX-99", "defeitos": ["cnpj_com_espaco"]},  # D-011
        {"centro_custo": None, "cnpj": None},  # ligado só pelo nome
        {"centro_custo": None, "cnpj": CNPJ_DE_FORA},  # D-012
    ],
)
def test_centro_em_duvida_escala(campos):
    um_achado = achado(fornecedor_cnpj=campos.get("cnpj") or CNPJ)

    x = decidir(None, um_achado, comprovante(**campos))

    assert x["acao"] == "escalar"


def test_copias_com_centros_diferentes_escalam():
    outra = comprovante(centro_custo="CC-FIN-01", arquivo="lote_b.txt")

    assert decidir(None, None, comprovante(), outra)["acao"] == "escalar"


def test_escolhido_que_sumiu_da_tabela_escala():
    assert decidir(um_achado=achado(linha=999))["acao"] == "escalar"


# ---------------------------------------------------------------- centro x padrão

DE_RH = "quatro@exemplo.test"


def da_folha(centro="CC-RH-02", **campos) -> dict:
    return comprovante(cnpj=CNPJ_FOLHA, centro_custo=centro, **campos)


@pytest.mark.parametrize("ordem", d.ORDENS)
@pytest.mark.parametrize("email", ["um@exemplo.test", DE_RH])
def test_folha_com_centro_de_outra_area_escala(email, ordem):
    um_achado = achado(fornecedor_cnpj=CNPJ_FOLHA)
    de_folha = pedido(email, menciona_folha=True)

    x = decidir(de_folha, um_achado, da_folha("CC-TI-01"), ordem=ordem)

    assert (x["acao"], x["regra_aplicada"], x["protocolo"]) == (
        "escalar",
        "regra_2",
        None,
    )


@pytest.mark.parametrize("ordem", d.ORDENS)
def test_pagamento_comum_com_centro_diferente_do_padrao_escala(ordem):
    # Quem pede é da área do centro escrito: sem a regra, receberia.
    cadastros = Cadastros(
        CADASTROS.nome_por_cnpj, CENTROS, {CNPJ: "CC-FIN-01", CNPJ_FOLHA: "CC-RH-02"}
    )

    x = d.decidir_todos(
        [pedido()], [achado()], [comprovante()], cadastros, PESSOAS, ordem
    )[0]

    assert (x["acao"], x["regra_aplicada"]) == ("escalar", "regra_2")
    assert "difere do padrão do fornecedor" in x["justificativa"]


@pytest.mark.parametrize("ordem", d.ORDENS)
def test_centro_igual_ao_padrao_continua_enviando(ordem):
    assert decidir(ordem=ordem)["acao"] == "enviar"


@pytest.mark.parametrize("ordem", d.ORDENS)
def test_folha_para_rh_continua_enviando(ordem):
    um_achado = achado(fornecedor_cnpj=CNPJ_FOLHA)
    de_folha = pedido(DE_RH, menciona_folha=True)

    x = decidir(de_folha, um_achado, da_folha(), ordem=ordem)

    assert (x["acao"], x["regra_aplicada"]) == ("enviar", "regra_1")


def test_codigo_inexistente_segue_a_d011_e_nao_conta_como_divergente():
    x = decidir(None, None, comprovante(centro_custo="CC-XX-99"))

    assert x["acao"] == "enviar"


@pytest.mark.parametrize("cnpj", [CNPJ_FOLHA, None])  # None: ligado pelo nome
def test_candidato_do_fornecedor_da_folha_conta_como_folha(cnpj):
    um_achado = achado("multiplos", fornecedor_cnpj=CNPJ_FOLHA)
    registro = comprovante(cnpj=cnpj, centro_custo="CC-TI-01")
    so_o_dia = {"valor_mencionado_min": None, "valor_mencionado_max": None}

    de_tech = decidir(pedido(**so_o_dia), um_achado, registro)
    de_rh = decidir(pedido(DE_RH, **so_o_dia), um_achado, registro)

    assert (de_tech["acao"], de_tech["regra_aplicada"]) == ("escalar", "regra_1")
    assert de_rh["acao"] == "pedir_informacao"


# ---------------------------------------------------------------- respostas e saída


def test_resposta_de_envio_cita_fornecedor_data_e_valor():
    resposta = decidir()["resposta_rascunho"]

    assert "Alfa Serviços Ltda" in resposta
    assert "10/03/2026" in resposta
    assert "R$ 1.500,00" in resposta


def test_escalada_nao_revela_fornecedor_valor_nem_motivo():
    resposta = decidir(pedido("dois@exemplo.test"))["resposta_rascunho"]

    for escondido in ("Alfa", "1.500", "centro de custo", "Tech", "permissão"):
        assert escondido not in resposta


def test_guarda_reprovada_vira_escalada_padrao():
    conta = f"{0:03d}/{0:04d}/{12345:05d}-6"
    cadastros = Cadastros({CNPJ: f"Empresa {conta}"}, CENTROS, {CNPJ: "CC-TI-01"})

    x = d.decidir_todos([pedido()], [achado()], [comprovante()], cadastros, PESSOAS)[0]

    assert (x["acao"], x["regra_aplicada"], x["protocolo"]) == (
        "escalar",
        "regra_4",
        None,
    )
    assert conta not in x["resposta_rascunho"]
    assert conta not in x["justificativa"]


def test_parquet_comeca_pelas_colunas_do_predicoes(tmp_path):
    caminho = tmp_path / "decisoes.parquet"

    d.gravar_parquet([decidir()], caminho)

    tabela = pq.read_table(caminho)
    assert tabela.column_names[: len(d.COLUNAS)] == list(d.COLUNAS)
    assert d.resumir(tabela.to_pylist())["acao"] == {"enviar": 1}


# ---------------------------------------------------------------- nome aproximado (D-021, A)

ZYXO_A, ZYXO_B = "33333333000133", "44444444000144"
CADASTROS_ZYXO = Cadastros(
    {ZYXO_A: "Zyxo Logística Ltda", ZYXO_B: "Zyxo Logistics Ltda"},
    CENTROS,
    {ZYXO_A: "CC-TI-01", ZYXO_B: "CC-TI-01"},
)


def decidir_nome_aproximado(email: str, **do_pagamento) -> tuple[dict, dict]:
    """Da busca até a decisão, com o nome escrito errado e ambíguo entre os dois Zyxo."""
    um_pedido = pedido(email) | {
        "fornecedor_mencionado": "ZYXO LOGISTIKA LTDA",
        "defeitos": [],
    }
    pagamento = comprovante(cnpj=ZYXO_A, favorecido="ZYXO LOGISTICA LTDA")
    pagamento |= do_pagamento
    achado = b.buscar_todos([um_pedido], [pagamento], CADASTROS_ZYXO)[0]
    decisao = d.decidir_todos(
        [um_pedido], [achado], [pagamento], CADASTROS_ZYXO, PESSOAS
    )[0]
    return decisao, achado


def test_nome_aproximado_por_data_e_valor_envia_ao_dono_do_centro():
    x, achado = decidir_nome_aproximado("um@exemplo.test")  # Tech, dona do CC-TI-01

    assert achado["resolucao_fornecedor"] == "aproximado"
    assert b.FLAG_POR_DATA_E_VALOR in x["flags"]
    assert (x["acao"], x["regra_aplicada"]) == ("enviar", "regra_2")
    assert x["justificativa"].startswith("Regra 2:")
    assert x["justificativa"].endswith(r.NOTA_DO_NOME_APROXIMADO)
    assert x["protocolo"] == "PAG-2026-000001"


def test_a_resposta_cita_o_fornecedor_do_cadastro_e_nao_o_nome_escrito():
    x, _ = decidir_nome_aproximado("um@exemplo.test")

    assert "Zyxo Logística Ltda" in x["resposta_rascunho"]
    assert "logistika" not in x["resposta_rascunho"].lower()
    assert len(x["resposta_rascunho"].splitlines()) <= 5


@pytest.mark.parametrize(
    ("email", "do_pagamento", "regra"),
    [
        ("dois@exemplo.test", {}, "regra_2"),  # Marketing, centro da Tech
        ("ninguem@exemplo.test", {}, "regra_2"),  # fora do cadastro
        (
            "um@exemplo.test",
            {"centro_custo": "CC-FIN-01"},
            "regra_2",
        ),  # centro diferente do padrão do fornecedor
        (
            "um@exemplo.test",
            {"centro_custo": "CC-RH-02"},
            "regra_2",
        ),  # centro da folha, e o padrão do fornecedor é outro
    ],
)
def test_nome_aproximado_nao_libera_quem_nao_tem_permissao(email, do_pagamento, regra):
    x, achado = decidir_nome_aproximado(email, **do_pagamento)

    assert achado["status_busca"] == "unico"  # a A achou o pagamento...
    assert (x["acao"], x["regra_aplicada"]) == (
        "escalar",
        regra,
    )  # ...e a política vetou
    assert x["justificativa"].startswith("Regra ")
    assert x["justificativa"].endswith(r.NOTA_DO_NOME_APROXIMADO)
    assert x["protocolo"] is None and x["arquivo"] is None
    assert "Zyxo" not in x["resposta_rascunho"]
