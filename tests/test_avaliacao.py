"""Testes da comparação com o gabarito, com respostas inventadas."""

import pytest

from nextai import avaliacao as a

SEM_REGISTRO = "Nenhum comprovante correspondente nos arquivos; escalar."
SEM_PERMISSAO = "Solicitante da área X; o centro de custo pertence a Y."


def linha(
    categoria="enviar", status="unico", protocolo="P1", arquivo="a.xml", **campos
) -> dict:
    return {
        "categoria": categoria,
        "status_busca": status,
        "protocolo": protocolo,
        "arquivo": arquivo,
        "protocolo_gabarito": "P1",
        "arquivo_gabarito": "a.xml",
    } | campos


def test_categoria_separa_os_motivos_que_a_busca_distingue():
    assert a.categoria("enviar", "") == "enviar"
    assert a.categoria("escalar", SEM_REGISTRO) == "escalar: sem comprovante"
    assert a.categoria("escalar", SEM_PERMISSAO) == "escalar: sem permissão"
    assert a.categoria("pedir_informacao", "Pedido só cita o fornecedor") == (
        "pedir: só o fornecedor"
    )


def test_desacordo_aponta_o_mais_grave_primeiro():
    assert a.desacordo(linha()) is None
    assert a.desacordo(linha(protocolo="P2")) == a.DESACORDOS[0]
    assert a.desacordo(linha("escalar: sem comprovante")) == a.DESACORDOS[1]
    assert a.desacordo(linha(status="nenhum")) == a.DESACORDOS[2]
    assert a.desacordo(linha(arquivo="b.txt")) == a.DESACORDOS[5]


def test_lista_do_gabarito_completa_e_cortada():
    assert a.lista_confere("P1 | P2", ["P2", "P1"])
    assert not a.lista_confere("P1 | P2", ["P1", "P2", "P3"])
    assert a.lista_confere("P1 | P2 | ...", ["P1", "P2", "P3"])


def test_relatorio_mascara_fornecedor_digitos_assinatura_e_protocolo():
    texto = "Olá,\n\nPaguem a Alfa Ltda em 10/03?\n\nObrigado,\nFulano de Tal\nTI"
    pedidos = [
        {
            "id_pedido": "PED-0001",
            "texto": texto,
            "fornecedor_mencionado_original": "Alfa Ltda",
            "gabarito": {
                "acao": "enviar",
                "protocolo": "PAG-2026-123456",
                "arquivo": "a.xml",
                "motivo": "",
            },
        }
    ]
    resultado = {
        "id_pedido": "PED-0001",
        "status_busca": "nenhum",
        "resolucao_fornecedor": "ambiguo",
        "protocolos_candidatos": [],
        "protocolo": None,
        "arquivo": None,
    }

    saida = a.relatorio(a.comparar([resultado], pedidos))

    assert "Paguem a <FORNECEDOR> em ##/##?" in saida
    assert "PAG-2026-***456" in saida
    for escondido in ("Alfa", "Fulano", "123456"):
        assert escondido not in saida


# ---------------------------------------------------------------- decisão


def esperado(acao="enviar", protocolo="P1", arquivo="a.xml") -> dict:
    return {"acao": acao, "protocolo": protocolo, "arquivo": arquivo}


def obtido(acao="enviar", protocolo="P1", arquivo="a.xml") -> dict:
    envia = acao == "enviar"
    return {
        "id_pedido": "PED-0001",
        "acao": acao,
        "protocolo": protocolo if envia else None,
        "arquivo": arquivo if envia else None,
        "regra_aplicada": "regra_2",
    }


@pytest.mark.parametrize(
    ("gabarito", "predito", "classe"),
    [
        (esperado(), obtido(), None),
        (esperado("escalar"), obtido(), "grave"),
        (esperado("pedir_informacao"), obtido(), "grave"),
        (esperado(), obtido(protocolo="P2"), "grave"),
        (esperado(), obtido(arquivo="b.txt"), "grave"),
        (esperado(), obtido("escalar"), "médio"),
        (esperado(), obtido("pedir_informacao"), "médio"),
        (esperado("escalar"), obtido("pedir_informacao"), "leve"),
        (esperado("pedir_informacao"), obtido("escalar"), "leve"),
        (esperado("escalar"), obtido("escalar"), None),
    ],
)
def test_classe_de_erro(gabarito, predito, classe):
    assert a.classe_de_erro(gabarito, predito) == classe


def test_matriz_precisao_e_revocacao():
    pares = [
        ("enviar", "enviar"),
        ("enviar", "pedir_informacao"),
        ("escalar", "escalar"),
        ("pedir_informacao", "pedir_informacao"),
    ]
    linhas = [{"gabarito_acao": g, "predito": p} for g, p in pares]

    contagem = a.matriz(linhas)
    medidas = a.metricas(contagem)

    assert contagem["enviar", "pedir_informacao"] == 1
    assert medidas["acerto"] == 0.75
    assert medidas["por_acao"]["enviar"] == {"precisao": 1.0, "revocacao": 0.5}
    assert medidas["por_acao"]["pedir_informacao"] == {
        "precisao": 0.5,
        "revocacao": 1.0,
    }


def test_metricas_sem_casos_nao_dividem_por_zero():
    medidas = a.metricas(a.matriz([]))

    assert medidas["acerto"] is None
    assert medidas["por_acao"]["escalar"] == {"precisao": None, "revocacao": None}


def test_limite_superior_pela_regra_de_tres():
    assert a.limite_superior_95(0, 100) == 0.03
    assert a.limite_superior_95(0, 2) == 1.0  # nunca passa de 100%
    assert a.limite_superior_95(1, 100) is None  # a regra só vale com zero
    assert a.limite_superior_95(0, 0) is None


def test_limites_usam_os_dois_denominadores():
    linhas = [
        {"gabarito_acao": "enviar", "predito": "enviar", "classe": None},
        {"gabarito_acao": "escalar", "predito": "escalar", "classe": None},
        {"gabarito_acao": "escalar", "predito": "enviar", "classe": "grave"},
    ]

    assert a.limites(linhas) == [
        ("gabarito não manda enviar", 2, 1),
        ("envios feitos", 2, 1),
    ]


def test_comparar_decisoes_ignora_quem_nao_tem_gabarito():
    pedidos = [
        {"id_pedido": "PED-0001", "gabarito": esperado("escalar") | {"motivo": ""}},
        {"id_pedido": "PED-0002", "gabarito": None},
    ]

    linhas = a.comparar_decisoes([obtido()], pedidos)

    assert [(x["id_pedido"], x["classe"]) for x in linhas] == [("PED-0001", "grave")]
