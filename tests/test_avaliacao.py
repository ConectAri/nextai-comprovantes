"""Testes da comparação com o gabarito, com respostas inventadas."""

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

    assert "Paguem a <FORNECEDOR> em 99/99?" in saida
    assert "PAG-2026-***456" in saida
    for escondido in ("Alfa", "Fulano", "123456"):
        assert escondido not in saida
