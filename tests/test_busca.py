"""Testes da busca, com fornecedores e pagamentos inventados."""

from datetime import date
from decimal import Decimal

import pyarrow.parquet as pq
import pytest

from nextai import busca as b
from nextai.cadastros import Cadastros, CentroDeCusto

ALFA, BETA = "11111111000111", "22222222000122"
ZYXO_A, ZYXO_B = "33333333000133", "44444444000144"
OMEGA, OMEGA_ENERGIA = "55555555000155", "66666666000166"
FOLHA = "77777777000177"

CADASTROS = Cadastros(
    {
        ALFA: "Alfa Serviços Ltda",
        BETA: "Beta Transportes S.A.",
        ZYXO_A: "Zyxo Logística Ltda",
        ZYXO_B: "Zyxo Logistics Ltda",
        OMEGA: "Omega Engenharia Ltda",
        OMEGA_ENERGIA: "Omega Energia Ltda",
        FOLHA: "Folha de pagamento - Colaboradores",
    },
    {"CC-TI-01": CentroDeCusto("Tech"), "CC-RH-02": CentroDeCusto("RH")},
    {ALFA: "CC-TI-01", FOLHA: "CC-RH-02"},
)


def comprovante(protocolo="PAG-2026-000001", **campos) -> dict:
    return {
        "protocolo": protocolo,
        "data": date(2026, 3, 10),
        "valor": Decimal("1500.00"),
        "cnpj": ALFA,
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


def pedido(fornecedor="ALFA SERVICOS LTDA", dia=None, valor=None, **campos) -> dict:
    inicio, fim = dia if isinstance(dia, tuple) else (dia, dia)
    minimo, maximo = valor if isinstance(valor, tuple) else (valor, valor)
    return {
        "id_pedido": "PED-0001",
        "fornecedor_mencionado": fornecedor,
        "data_mencionada_min": inicio,
        "data_mencionada_max": fim,
        "valor_mencionado_min": Decimal(minimo) if minimo else None,
        "valor_mencionado_max": Decimal(maximo) if maximo else None,
        "menciona_folha": False,
        "defeitos": [],
    } | campos


DIA = date(2026, 3, 10)
MARCO = (date(2026, 3, 1), date(2026, 3, 31))


def buscar(um_pedido: dict, *comprovantes: dict) -> dict:
    return b.buscar_todos([um_pedido], list(comprovantes), CADASTROS)[0]


def test_nome_compara_sem_acento_caixa_e_pontuacao():
    assert b.chave_do_nome("  Água  & Cia. S.A. ") == "AGUA CIA SA"
    assert b.chave_do_nome(None) == ""


# ---------------------------------------------------------------- um por status


def test_status_sem_informacao_minima_quando_so_ha_o_fornecedor():
    r = buscar(pedido(), comprovante())

    assert r["status_busca"] == "sem_informacao_minima"
    assert r["protocolos_candidatos"] == []
    assert r["protocolo"] is None


def test_status_nenhum_quando_nada_bate():
    r = buscar(pedido(dia=DIA, valor="999.00"), comprovante())

    assert r["status_busca"] == "nenhum"
    assert r["n_candidatos"] == 0


def test_status_unico_registra_protocolo_e_origem():
    outro_dia = comprovante("PAG-2026-000002", data=date(2026, 3, 11))

    r = buscar(pedido("Alfa Serviços Ltda.", dia=DIA), comprovante(), outro_dia)

    assert r["status_busca"] == "unico"
    assert r["resolucao_fornecedor"] == "exato"
    assert (r["protocolo"], r["arquivo"], r["linha"]) == (
        "PAG-2026-000001",
        "lote_a.xml",
        10,
    )


def test_status_multiplos_quando_ha_dois_pagamentos_no_mes():
    segundo = comprovante("PAG-2026-000002", data=date(2026, 3, 20))

    r = buscar(pedido(dia=MARCO), comprovante(), segundo)

    assert r["status_busca"] == "multiplos"
    assert r["protocolos_candidatos"] == ["PAG-2026-000001", "PAG-2026-000002"]
    assert r["protocolo"] is None


# ---------------------------------------------------------------- vias e elegibilidade


def test_copias_sao_um_pagamento_e_vale_a_segunda_via():
    original = comprovante()
    segunda = comprovante(via=2, arquivo="lote_b.txt")

    r = buscar(pedido(dia=DIA), original, segunda)

    assert r["status_busca"] == "unico"
    assert r["n_candidatos"] == 1
    assert r["arquivo"] == "lote_b.txt"


def test_copia_completa_o_dado_que_falta_na_outra():
    sem_data = comprovante(data=None, via=2, arquivo="lote_b.txt")

    r = buscar(pedido(dia=DIA), comprovante(), sem_data)

    assert r["status_busca"] == "unico"


@pytest.mark.parametrize(
    "defeito",
    [
        {"protocolo": None},  # D-010
        {"valor": Decimal("-1500.00"), "elegivel_envio": False},  # D-013
        {"data": None},  # D-014
        {"data": date(2062, 3, 10), "defeitos": ["data_no_futuro"]},  # D-023
    ],
)
def test_pagamento_inelegivel_nunca_e_escolhido(defeito):
    registro = comprovante(**defeito)
    valor = "1500.00" if registro["valor"] > 0 else None

    r = buscar(pedido(dia=DIA, valor=valor), registro)

    assert r["protocolo"] is None
    assert r["status_busca"] == "nenhum"


def test_copias_com_dados_diferentes_nao_sao_enviadas():
    divergente = comprovante(valor=Decimal("1600.00"), arquivo="lote_b.txt")

    r = buscar(pedido(dia=DIA), comprovante(), divergente)

    assert r["status_busca"] == "nenhum"
    assert "so_candidato_inelegivel" in r["flags"]


# ---------------------------------------------------------------- compatibilidade


def test_pagamento_sem_data_conta_como_possivel_no_pedido_so_com_o_mes():
    sem_data = comprovante("PAG-2026-000002", data=None)

    r = buscar(pedido(dia=MARCO), comprovante(), sem_data)

    assert r["status_busca"] == "multiplos"


def test_so_pagamentos_sem_data_nao_contam_como_achado():
    sem_data = [comprovante(f"PAG-2026-00000{n}", data=None) for n in (1, 2)]

    r = buscar(pedido(dia=MARCO), *sem_data)

    assert r["status_busca"] == "nenhum"
    assert "so_candidato_inelegivel" in r["flags"]


def test_valor_exato_nao_e_confundido_com_pagamento_sem_valor():
    sem_valor = comprovante("PAG-2026-000002", valor=None)

    r = buscar(pedido(valor="1500.00"), comprovante(), sem_valor)

    assert r["status_busca"] == "unico"


def test_valor_aproximado_aceita_a_faixa_e_marca():
    r = buscar(pedido(dia=DIA, valor=("1450.00", "1550.00")), comprovante())

    assert r["status_busca"] == "unico"
    assert "valor_na_faixa" in r["flags"]


def test_informacao_nao_extraida_impede_o_filtro():
    r = buscar(pedido(dia=DIA, defeitos=["varios_valores"]), comprovante())

    assert r["status_busca"] == "sem_informacao_minima"
    assert "pedido_com_informacao_nao_usada" in r["flags"]


# ---------------------------------------------------------------- CNPJ


def test_liga_pelo_cnpj_e_nao_pelo_favorecido():
    mesmo_nome_outro_cnpj = comprovante(cnpj="99999999000199")

    r = buscar(pedido(dia=DIA), mesmo_nome_outro_cnpj)

    assert r["status_busca"] == "nenhum"


def test_comprovante_sem_cnpj_so_entra_pelo_nome_exato():
    exato = comprovante(cnpj=None)
    parecido = comprovante(
        "PAG-2026-000002", cnpj=None, favorecido="ALFA SERVICSO LTDA"
    )

    r = buscar(pedido(dia=DIA), exato, parecido)

    assert r["protocolo"] == "PAG-2026-000001"
    assert "comprovante_sem_cnpj" in r["flags"]


# ---------------------------------------------------------------- nome aproximado


def test_grafia_errada_com_confirmacao_e_aceita():
    r = buscar(pedido("ALFA SERVICSO LTDA", dia=DIA), comprovante())

    assert r["status_busca"] == "unico"
    assert r["resolucao_fornecedor"] == "aproximado"
    assert r["fornecedor_cnpj"] == ALFA
    assert "fornecedor_aproximado" in r["flags"]


def test_grafia_errada_sem_data_nem_valor_que_confirme_nao_e_aceita():
    r = buscar(pedido("ALFA SERVICSO LTDA", valor="999.00"), comprovante())

    assert r["status_busca"] == "nenhum"
    assert r["resolucao_fornecedor"] == "nao_encontrado"
    assert "nome_sem_confirmacao" in r["flags"]


# ---------------------------------------------------------------- alternativa A (D-021)
# Só o nome que a regra de sempre deixou ambíguo; aceita o único fornecedor do
# cadastro com um único pagamento em que a data E o valor conferem.

PEDIDO_ZYXO = ("ZYXO LOGISTIKA LTDA", DIA, "1500.00")  # parecido com os dois Zyxo


def pedido_zyxo(**campos) -> dict:
    nome, dia, valor = PEDIDO_ZYXO
    return pedido(nome, dia=dia, valor=valor, **campos)


def da_zyxo(protocolo="PAG-2026-000001", cnpj=ZYXO_A, **campos) -> dict:
    nome = "ZYXO LOGISTICA LTDA" if cnpj == ZYXO_A else "ZYXO LOGISTICS LTDA"
    return comprovante(protocolo, cnpj=cnpj, favorecido=nome, **campos)


def buscar_sem_a(um_pedido: dict, *comprovantes: dict) -> dict:
    """A regra de antes da A, para comparar."""
    registros = list(comprovantes)
    fornecedores = b.montar_fornecedores(CADASTROS, registros)
    indice = b.indexar(b.agrupar_pagamentos(registros))
    return b.buscar(um_pedido, fornecedores, indice, alternativa_a=False)


def test_a_aceita_o_unico_nome_com_pagamento_de_data_e_valor():
    r = buscar(pedido_zyxo(), da_zyxo())

    assert r["resolucao_fornecedor"] == "aproximado"
    assert r["fornecedor_cnpj"] == ZYXO_A
    assert r["status_busca"] == "unico"
    assert r["protocolo"] == "PAG-2026-000001"
    assert b.FLAG_POR_DATA_E_VALOR in r["flags"]
    assert "fornecedor_aproximado" in r["flags"]
    assert "fornecedor_ambiguo" not in r["flags"]


def test_a_recusa_se_dois_nomes_tem_pagamento_compativel():
    da_outra = da_zyxo("PAG-2026-000002", cnpj=ZYXO_B)

    r = buscar(pedido_zyxo(), da_zyxo(), da_outra)

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["status_busca"] == "multiplos"
    assert r["protocolo"] is None
    assert "fornecedor_ambiguo" in r["flags"]
    assert b.FLAG_POR_DATA_E_VALOR not in r["flags"]


@pytest.mark.parametrize(
    ("um_pedido", "da_zyxo_com", "status"),
    [
        # o dia confere e o valor contradiz: nenhum pagamento compatível
        (pedido_zyxo(), {"valor": Decimal("1600.00")}, "nenhum"),
        # só o dia no pedido: falta o valor para a A confirmar
        (pedido(PEDIDO_ZYXO[0], dia=DIA), {}, "multiplos"),
        # só o valor no pedido: falta a data
        (pedido(PEDIDO_ZYXO[0], valor="1500.00"), {}, "multiplos"),
        # o pagamento não tem valor: só a data confere
        (pedido_zyxo(), {"valor": None}, "multiplos"),
    ],
)
def test_a_recusa_sem_pagamento_com_data_e_valor_conferindo(
    um_pedido, da_zyxo_com, status
):
    r = buscar(um_pedido, da_zyxo(**da_zyxo_com))

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["status_busca"] == status
    assert r["protocolo"] is None
    assert b.FLAG_POR_DATA_E_VALOR not in r["flags"]


def test_a_recusa_se_o_unico_nome_tem_dois_pagamentos_compativeis():
    r = buscar(pedido_zyxo(), da_zyxo(), da_zyxo("PAG-2026-000002"))

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["status_busca"] == "multiplos"
    assert r["protocolo"] is None


def test_a_recusa_se_um_nome_de_fora_tem_pagamento_igual():
    de_fora = comprovante(
        "PAG-2026-000002", cnpj="99999999000199", favorecido="ZYXO LOGISTIKA LTD"
    )

    r = buscar(pedido_zyxo(), da_zyxo(), de_fora)

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["protocolo"] is None


def test_a_nunca_aceita_nome_de_fora_do_cadastro():
    de_fora = comprovante(
        "PAG-2026-000002", cnpj="99999999000199", favorecido="ZYXO LOGISTIKA LTD"
    )
    outro_valor = da_zyxo(valor=Decimal("1600.00"))  # o do cadastro não confere

    r = buscar(pedido_zyxo(), outro_valor, de_fora)

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["fornecedor_cnpj"] is None
    assert r["protocolo"] is None


@pytest.mark.parametrize(
    ("um_pedido", "tipo"),
    [
        (pedido("ALFA SERVICOS LTDA", dia=DIA, valor="1500.00"), "exato"),
        (pedido("ALFA SERVICSO LTDA", dia=DIA), "aproximado"),
        (pedido("ALFA SERVICSO LTDA", valor="999.00"), "nao_encontrado"),
        (pedido("ZETA CONSULTORIA ME", dia=DIA, valor="1500.00"), "nao_encontrado"),
    ],
)
def test_a_nao_muda_o_que_a_regra_de_sempre_ja_aceitava_ou_nao_achava(um_pedido, tipo):
    r = buscar(um_pedido, comprovante())

    assert r["resolucao_fornecedor"] == tipo
    assert r == buscar_sem_a(um_pedido, comprovante())
    assert b.FLAG_POR_DATA_E_VALOR not in r["flags"]


def test_a_nao_se_aplica_a_pedido_de_folha_com_nome():
    um_pedido = pedido("ALFA SERVICOS LTDA", dia=DIA, valor="1500.00")
    um_pedido["menciona_folha"] = True

    r = buscar(um_pedido, comprovante())

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r == buscar_sem_a(um_pedido, comprovante())


def test_sem_a_o_mesmo_pedido_continua_ambiguo():
    r = buscar_sem_a(pedido_zyxo(), da_zyxo())

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["status_busca"] == "multiplos"
    assert b.FLAG_POR_DATA_E_VALOR not in r["flags"]


def test_segundo_nome_sem_margem_deixa_ambiguo():
    # 97,6 contra 84,2: só um passa de 85, e a diferença de 13 basta.
    da_omega = comprovante(cnpj=OMEGA, favorecido="OMEGA ENGENHARIA LTDA")
    um_pedido = pedido("OMEGA ENGENHARA LTDA", dia=DIA)

    assert buscar(um_pedido, da_omega)["resolucao_fornecedor"] == "aproximado"

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(b, "MARGEM_NOME", 15)
        assert buscar(um_pedido, da_omega)["resolucao_fornecedor"] == "ambiguo"


def test_nome_pago_fora_do_cadastro_concorre_com_o_cadastrado():
    da_alfa = comprovante()
    de_fora = comprovante(
        "PAG-2026-000002", cnpj="99999999000199", favorecido="ALFA SERVICO LTDA"
    )

    r = buscar(pedido("ALFA SERVICSO LTDA", dia=DIA), da_alfa, de_fora)

    assert r["resolucao_fornecedor"] == "ambiguo"
    assert r["protocolo"] is None


def test_nome_desconhecido_nao_e_encontrado():
    r = buscar(pedido("ZETA CONSULTORIA ME", dia=DIA), comprovante())

    assert r["resolucao_fornecedor"] == "nao_encontrado"
    assert r["status_busca"] == "nenhum"


# ---------------------------------------------------------------- folha e saída


def test_folha_usa_o_fornecedor_do_centro_de_custo_da_folha():
    da_folha = comprovante(cnpj=FOLHA, centro_custo="CC-RH-02")
    um_pedido = pedido(None, dia=MARCO, valor="1500.00", menciona_folha=True)

    r = buscar(um_pedido, da_folha, comprovante("PAG-2026-000002"))

    assert r["status_busca"] == "unico"
    assert r["protocolo"] == "PAG-2026-000001"
    assert "folha" in r["flags"]


def test_parquet_guarda_uma_linha_por_pedido(tmp_path):
    resultados = b.buscar_todos(
        [pedido(dia=DIA), pedido(id_pedido="PED-0002")], [comprovante()], CADASTROS
    )
    caminho = tmp_path / "busca.parquet"

    b.gravar_parquet(resultados, caminho)

    lido = pq.read_table(caminho).to_pylist()
    assert [x["id_pedido"] for x in lido] == ["PED-0001", "PED-0002"]
    assert lido[0]["protocolos_candidatos"] == ["PAG-2026-000001"]
    assert b.resumir(resultados)["status_busca"] == {
        "unico": 1,
        "sem_informacao_minima": 1,
    }
