"""Geração e validação do predicoes.csv, só com dados inventados."""

import csv

import pandas as pd
import pytest

from nextai import predicoes as p

P = [f"PAG-2000-{n:06d}" for n in range(1, 9)]
ARQUIVOS = {"lote_200001_01.xml", "remessa_2000_0001.xml"}
ARQUIVO = "lote_200001_01.xml"
RESPOSTA = (
    "Olá! O comprovante do pagamento segue em anexo.\n"
    "Fornecedor: Zyxo Serviços Ltda, filial 2\n"
    "Data: 01/02/2000 | Valor: R$ 1.234.567,89\n"
    "Qualquer dúvida, estou à disposição."
)


def decisao(id_pedido="PED-0001", acao="enviar", **campos) -> dict:
    envia = acao == "enviar"
    return {
        "id_pedido": id_pedido,
        "acao": acao,
        "protocolo": P[0] if envia else None,
        "arquivo": ARQUIVO if envia else None,
        "justificativa": "Regra 2: o centro de custo CC-TI-01 pertence a Tech.",
        "resposta_rascunho": RESPOSTA,
        "regra_aplicada": "regra_2",
        "protocolo_identificado": P[0] if envia else None,
        "arquivo_identificado": ARQUIVO if envia else None,
        "protocolos_candidatos": [],
    } | campos


IDENTIFICADO = {"protocolo_identificado": P[0], "arquivo_identificado": ARQUIVO}

# (decisão, protocolo e arquivo no formato do treino)
CASOS = {
    "enviar": (decisao(), (P[0], ARQUIVO)),
    "escalar sem permissão": (
        decisao(acao="escalar", **IDENTIFICADO),
        (P[0], ARQUIVO),
    ),
    "escalar folha": (
        decisao(acao="escalar", regra_aplicada="regra_1", **IDENTIFICADO),
        (P[0], ARQUIVO),
    ),
    "escalar financeiro": (
        decisao(acao="escalar", regra_aplicada="observacao_financeiro", **IDENTIFICADO),
        (P[0], ARQUIVO),
    ),
    "escalar pela guarda": (
        decisao(acao="escalar", regra_aplicada="regra_4", **IDENTIFICADO),
        ("", ""),
    ),
    "escalar sem comprovante": (
        decisao(acao="escalar", regra_aplicada="regra_5"),
        ("", ""),
    ),
    "escalar sem permissão em vários": (
        decisao(acao="escalar", protocolos_candidatos=P[:2]),
        ("", ""),
    ),
    "perguntar entre dois, em ordem": (
        decisao(acao="pedir_informacao", protocolos_candidatos=[P[1], P[0]]),
        (f"{P[0]} | {P[1]}", ""),
    ),
    "perguntar entre seis": (
        decisao(acao="pedir_informacao", protocolos_candidatos=P[:6]),
        (" | ".join(P[:6]), ""),
    ),
    "perguntar entre oito": (
        decisao(acao="pedir_informacao", protocolos_candidatos=P[::-1]),
        (" | ".join(P[:6]) + " | ...", ""),
    ),
    "perguntar com um só candidato": (
        decisao(acao="pedir_informacao", protocolos_candidatos=P[:1]),
        ("", ""),
    ),
    "perguntar sem candidato": (decisao(acao="pedir_informacao"), ("", "")),
}


@pytest.mark.parametrize("caso", CASOS)
def test_formato_do_treino_por_acao(caso):
    entrada, esperado = CASOS[caso]

    assert p.protocolo_e_arquivo(entrada) == esperado


@pytest.mark.parametrize("caso", CASOS)
def test_modo_estrito_so_preenche_quem_envia(caso):
    entrada, esperado = CASOS[caso]
    if entrada["acao"] != "enviar":
        esperado = ("", "")

    assert p.protocolo_e_arquivo(entrada, "estrito") == esperado


def test_ids_do_gabarito_ficam_fora_e_a_saida_sai_em_ordem(tmp_path):
    treino = tmp_path / p.ARQUIVO_DO_TREINO
    treino.parent.mkdir()
    treino.write_text(
        "id_pedido,acao,protocolo,arquivo,motivo\r\nPED-0002,escalar,,,x\r\n",
        encoding="utf-8",
    )
    decisoes = [decisao(f"PED-000{n}") for n in (3, 2, 1)]

    excluidos = p.ids_do_gabarito(tmp_path)
    linhas = p.montar_linhas(decisoes, excluidos)

    assert excluidos == {"PED-0002"}
    assert [x["id_pedido"] for x in linhas] == ["PED-0001", "PED-0003"]


def test_cabecalho_ordem_e_estilo_do_arquivo(tmp_path):
    caminho = tmp_path / "predicoes.csv"
    linhas = p.montar_linhas([decisao()], excluidos=())

    p.gravar_csv(linhas, caminho)
    texto = caminho.read_bytes().decode("utf-8")

    assert texto.splitlines()[0] == (
        "id_pedido,acao,protocolo,arquivo,justificativa,resposta_rascunho"
    )
    assert "\r" not in texto
    assert texto.splitlines()[1].startswith(f"PED-0001,enviar,{P[0]},{ARQUIVO},Regra")
    assert '"Olá!' in texto  # aspas só no campo que precisa
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        assert list(csv.DictReader(arquivo)) == linhas
    assert pd.read_csv(caminho)["resposta_rascunho"][0] == RESPOSTA


# ------------------------------------------------------------------ validação

CRITERIOS = {
    "excluidos": {"PED-0099"},
    "nomes": ["Pessoa Inventada"],
    "arquivos": ARQUIVOS,
    "total": 2,
}


def linhas_validas() -> list[dict]:
    decisoes = [decisao("PED-0001"), decisao("PED-0002", "pedir_informacao")]
    return p.montar_linhas(decisoes, excluidos=())


def escrever(tmp_path, linhas):
    caminho = tmp_path / "predicoes.csv"
    p.gravar_csv(linhas, caminho)
    return caminho


def test_arquivo_valido_passa(tmp_path):
    p.validar(escrever(tmp_path, linhas_validas()), **CRITERIOS)


DEFEITOS = [
    ({"id_pedido": "PED-0002"}, "id_pedido repetido"),
    ({"id_pedido": "PED-0099"}, "pedido do gabarito"),
    ({"id_pedido": "7"}, "id_pedido fora do formato"),
    ({"acao": "Enviar"}, "ação desconhecida"),
    ({"protocolo": ""}, "enviar sem protocolo"),
    ({"arquivo": ""}, "sem arquivo"),
    ({"protocolo": f"{P[0]} | {P[1]}"}, "mais de um protocolo"),
    ({"protocolo": "12345-6"}, "protocolo fora do formato"),
    ({"arquivo": "conta_12345.txt"}, "arquivo que não existe"),
    ({"resposta_rascunho": "a\n" * 6}, "mais de 5 linhas"),
    ({"justificativa": "ver um@exemplo.test"}, "e-mail na coluna justificativa"),
    ({"justificativa": "CNPJ 11.111.111/1111-11"}, "CNPJ na coluna"),
    ({"resposta_rascunho": "Olá, pessoa inventada!"}, "nome de solicitante"),
    ({"justificativa": "de pessoa.inventada"}, "nome de solicitante"),
    ({"resposta_rascunho": "Conta 00000-0"}, "sequência longa de dígitos"),
    (
        {"justificativa": "00000.00000 00000.000000"},
        "sequência longa de dígitos",
    ),
]


@pytest.mark.parametrize(("mudanca", "erro"), DEFEITOS)
def test_cada_defeito_reprova(tmp_path, mudanca, erro):
    linhas = linhas_validas()
    linhas[0] |= mudanca

    with pytest.raises(p.SaidaInvalida, match=erro):
        p.validar(escrever(tmp_path, linhas), **CRITERIOS)


def test_o_erro_nao_repete_o_valor(tmp_path):
    linhas = linhas_validas()
    linhas[1] |= {"justificativa": "um@exemplo.test"}

    with pytest.raises(p.SaidaInvalida) as erro:
        p.validar(escrever(tmp_path, linhas), **CRITERIOS)

    assert "exemplo.test" not in str(erro.value)
    assert "a 1ª é a 2" in str(erro.value)


def test_numero_errado_de_linhas(tmp_path):
    with pytest.raises(p.SaidaInvalida, match="esperadas 7800 linhas, lidas 2"):
        p.validar(escrever(tmp_path, linhas_validas()), **CRITERIOS | {"total": 7800})


@pytest.mark.parametrize(
    ("antigo", "novo", "erro"),
    [
        ("id_pedido,acao", "acao,id_pedido", "cabeçalho"),
        ("id_pedido,acao", "id_pedido,Acao", "cabeçalho"),
        ("\n", "\r\n", "LF"),
        ("PED-0001,", "PED-0001,extra,", "número errado de colunas"),
    ],
)
def test_arquivo_adulterado_reprova(tmp_path, antigo, novo, erro):
    caminho = escrever(tmp_path, linhas_validas())
    texto = caminho.read_bytes().decode("utf-8")
    caminho.write_bytes(texto.replace(antigo, novo).encode("utf-8"))

    with pytest.raises(p.SaidaInvalida, match=erro):
        p.validar(caminho, **CRITERIOS)


def test_pandas_lendo_diferente_reprova(tmp_path, monkeypatch):
    caminho = escrever(tmp_path, linhas_validas())
    ler = pd.read_csv
    monkeypatch.setattr(p.pd, "read_csv", lambda *a, **k: ler(*a, **k).head(1))

    with pytest.raises(p.SaidaInvalida, match="pandas"):
        p.validar(caminho, **CRITERIOS)


def test_saida_reprovada_nao_substitui_o_arquivo(tmp_path):
    destino = tmp_path / "predicoes.csv"
    destino.write_text("anterior", encoding="utf-8")
    linhas = linhas_validas()
    linhas[0] |= {"protocolo": ""}

    with pytest.raises(p.SaidaInvalida):
        p.publicar(linhas, destino, **CRITERIOS)

    assert destino.read_text(encoding="utf-8") == "anterior"
    assert list(tmp_path.iterdir()) == [destino]


def test_publicar_devolve_o_mesmo_hash_para_a_mesma_saida(tmp_path):
    destino = tmp_path / "predicoes.csv"

    primeiro = p.publicar(linhas_validas(), destino, **CRITERIOS)
    segundo = p.publicar(linhas_validas(), destino, **CRITERIOS)

    assert primeiro == segundo
    assert len(primeiro) == 64


def test_resumo_conta_so_o_que_entrou_no_arquivo():
    decisoes = [decisao("PED-0001"), decisao("PED-0002", "escalar", **IDENTIFICADO)]
    linhas = p.montar_linhas(decisoes, excluidos={"PED-0001"})

    resumo = p.resumir(decisoes, {"PED-0001": "csv", "PED-0002": "eml"}, linhas)

    assert resumo["linhas"] == 1
    assert resumo["origem"] == {"eml": 1}
    assert resumo["escalonamentos"] == 1
    assert resumo["com_protocolo_por_acao"] == {"escalar": 1}
