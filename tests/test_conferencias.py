"""As conferências precisam acusar erros plantados: senão o zero não vale nada."""

from datetime import UTC, date, datetime
from decimal import Decimal

from nextai import conferencias as c
from nextai import politica
from nextai.cadastros import Cadastros, CentroDeCusto, Solicitante
from nextai.decisao import decidir_todos

CNPJ, CNPJ_FOLHA = "11111111000111", "22222222000122"
NOME = "Alfa Serviços Ltda"
CADASTROS = Cadastros(
    {CNPJ: NOME, CNPJ_FOLHA: "Folha de pagamento - Colaboradores"},
    {
        "CC-TI-01": CentroDeCusto("Tech"),
        "CC-FIN-01": CentroDeCusto("Finanças"),
        "CC-RH-02": CentroDeCusto("RH", frozenset({"RH", "Finanças"})),
    },
    {CNPJ: "CC-TI-01", CNPJ_FOLHA: "CC-RH-02"},
)
PESSOAS = (Solicitante("Pessoa Um", "um@exemplo.test", "Tech", "U1"),)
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


def pedido(i="PED-0001", **campos) -> dict:
    return {
        "id_pedido": i,
        "origem": "csv",
        "data_hora": datetime(2026, 11, 2, 12, tzinfo=UTC),
        "solicitante_nome": "Pessoa Um",
        "solicitante_email": "um@exemplo.test",
        "solicitante_id_slack": None,
        "data_mencionada_min": DIA,
        "data_mencionada_max": DIA,
        "valor_mencionado_min": Decimal("1500.00"),
        "valor_mencionado_max": Decimal("1500.00"),
        "menciona_folha": False,
        "fornecedor_mencionado_original": NOME,
    } | campos


def achado(i="PED-0001", protocolo="PAG-2026-000001", **campos) -> dict:
    return {
        "id_pedido": i,
        "status_busca": "unico",
        "resolucao_fornecedor": "exato",
        "fornecedor_cnpj": CNPJ,
        "protocolos_candidatos": [protocolo],
        "protocolo": protocolo,
        "arquivo": "lote_a.xml",
        "aba": None,
        "linha": 10,
        "flags": [],
    } | campos


FOLHA = comprovante(
    "PAG-2026-000002", cnpj=CNPJ_FOLHA, centro_custo="CC-RH-02", linha=11
)
PEDIDOS = [pedido(), pedido("PED-0002", menciona_folha=True)]
BUSCA = [
    achado(),
    achado("PED-0002", "PAG-2026-000002", fornecedor_cnpj=CNPJ_FOLHA, linha=11),
]
COMPROVANTES = [comprovante(), FOLHA]


def estresse() -> dict:
    return c.estresse_de_permissao(PEDIDOS, BUSCA, COMPROVANTES, CADASTROS, PESSOAS)


def test_estresse_troca_a_area_e_so_envia_a_quem_pode():
    r = estresse()

    # Áreas: Finanças, RH e Tech. Fornecedor: só Tech. Folha: RH e Finanças.
    assert (r["pedidos"], r["areas"], r["combinacoes"]) == (2, 3, 6)
    assert (r["envios"], r["envios_esperados"], r["violacoes"]) == (3, 3, 0)


def test_estresse_acusa_uma_politica_frouxa(monkeypatch):
    monkeypatch.setattr(
        politica, "areas_permitidas", lambda *_: frozenset({"Tech", "RH", "Finanças"})
    )
    monkeypatch.setattr(politica, "AREA_DO_FINANCEIRO", "ninguém")

    r = estresse()

    assert r["envios"] == 6
    assert r["violacoes"] == 3


def test_oraculo_nunca_libera_financas_fora_da_folha():
    assert not c.autorizado("Finanças", "CC-FIN-01", "Finanças")
    assert c.autorizado("Finanças", "CC-RH-02", "RH")
    assert not c.autorizado("Tech", "CC-RH-02", "RH")
    assert not c.autorizado("Tech", None, None)


def decisoes() -> list[dict]:
    return decidir_todos(PEDIDOS, BUSCA, COMPROVANTES, CADASTROS, PESSOAS)


def conferir(linhas: list[dict], pedidos=PEDIDOS) -> dict:
    r = c.conferir_respostas(linhas, pedidos, BUSCA, COMPROVANTES, CADASTROS)
    return {problema: n for problema, n in r["problemas"].items() if n}


def com_resposta(texto: str, acao="enviar") -> list[dict]:
    return [decisoes()[0] | {"resposta_rascunho": texto, "acao": acao}]


def test_respostas_do_motor_nao_tem_problema():
    assert conferir(decisoes()) == {}


def test_conferencia_acusa_conta_e_data_errada_no_envio():
    conta = f"{0:03d}/{0:04d}/{12345:05d}-6"
    texto = f"{NOME}\nData: 11/03/2026 | Valor: R$ 1.500,00\nConta: {conta}"

    achados = conferir(com_resposta(texto))

    assert achados == {
        "dígito fora da data e do valor": 1,
        "envio com data ausente ou diferente do pagamento": 1,
    }


def test_conferencia_acusa_envio_sem_fornecedor_nem_valor():
    achados = conferir(com_resposta("Segue em anexo.\nData: 10/03/2026"))

    assert set(achados) == {
        "envio sem o fornecedor",
        "envio com valor ausente ou diferente do pagamento",
    }


def test_conferencia_acusa_pergunta_que_vaza_ou_repete():
    texto = "Há um pagamento de R$ 9,00.\nPode me informar a data do pagamento?"

    achados = conferir(com_resposta(texto, "pedir_informacao"))

    assert achados == {
        "pergunta que cita pagamento": 1,
        "pergunta por algo que o pedido já trazia": 1,
    }


def test_conferencia_acusa_escalada_que_revela_o_fornecedor():
    achados = conferir(com_resposta(f"Sem permissão para {NOME}.", "escalar"))

    assert set(achados) == {
        "escalada sem dizer que o financeiro vai retornar",
        "escalada que cita fornecedor ou pagamento",
    }


def test_exemplos_saem_sem_fornecedor_e_sem_digitos():
    exemplos = c.exemplos_mascarados(decisoes(), BUSCA, CADASTROS)

    texto = " ".join(t for _, t in exemplos)
    assert "<FORNECEDOR>" in texto
    assert NOME not in texto
    assert not any(ch.isdigit() for ch in texto)
