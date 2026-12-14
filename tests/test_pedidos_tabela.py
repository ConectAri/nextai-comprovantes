"""Identificação do solicitante, área do cadastro e tabela única (dados inventados)."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import openpyxl
import pytest

from nextai.cadastros import Solicitante
from nextai.pedidos import anexar_gabarito, gravar_parquet, montar_tabela, resumir
from nextai.pedidos.comum import FUSO, PedidoBruto
from nextai.pedidos.solicitante import area_declarada_no_texto, identificar

ANA = Solicitante("Ana Exemplo", "ana@x.example", "Tech", "U1")
RUI = Solicitante("Rui Modelo", "rui@x.example", "RH", "U2")
CADASTRO = (ANA, RUI)


def _pedido(**campos) -> PedidoBruto:
    quando = datetime(2026, 11, 3, 9, tzinfo=FUSO)
    return PedidoBruto("PED-1", "csv", quando, "oi", "oi", **campos)


@pytest.mark.parametrize(
    "campos", [{"email": "ana@x.example"}, {"id_slack": "U1"}, {"nome": "ana exemplo"}]
)
def test_identifica_por_email_id_slack_ou_nome(campos):
    assert identificar(_pedido(**campos), CADASTRO)[0] == ANA


def test_identificador_desconhecido_nao_herda_area_pelo_nome():
    pedido = _pedido(email="alguem@fora.example", nome="Rui Modelo")
    assert identificar(pedido, CADASTRO) == (None, ["solicitante_nao_cadastrado"])


def test_nome_e_assinatura_diferentes_do_cadastro_sao_marcados():
    pedido = _pedido(
        email="ana@x.example", nome="Rui Modelo", nome_assinatura="Rui Modelo"
    )
    solicitante, defeitos = identificar(pedido, CADASTRO)
    assert solicitante == ANA
    assert defeitos == [
        "solicitante_nome_diverge_do_cadastro",
        "assinatura_diverge_do_cadastro",
    ]


def test_area_declarada_no_corpo():
    assert area_declarada_no_texto("Oi, sou do time de RH.", ["RH", "Tech"]) == "RH"
    assert area_declarada_no_texto("comprovante da RH Ltda", ["RH"]) is None


def _base_sintetica(base: Path) -> Path:
    livro = openpyxl.Workbook()
    livro.active.title = "centros_de_custo"
    livro.active.append(["codigo"])
    fornecedores = livro.create_sheet("fornecedores")
    fornecedores.append(["razao_social", "cnpj", "centro_custo_padrao"])
    fornecedores.append(["Empresa Teste Ltda", "11.111.111/0001-11", "CC-X-01"])
    solicitantes = livro.create_sheet("solicitantes")
    solicitantes.append(["nome", "email", "area", "id_slack"])
    for s in CADASTRO:
        solicitantes.append([s.nome, s.email, s.area, s.id_slack])
    livro.save(base / "centros_de_custo.xlsx")

    pasta = base / "pedidos"
    (pasta / "emails").mkdir(parents=True)
    # Ana é de Tech, mas o pedido diz RH.
    (pasta / "pedidos.csv").write_text(
        "id_pedido,data_hora,solicitante,email,area,texto\n"
        "PED-1,2026-11-03 09:00,Ana Exemplo,ana@x.example,RH,"
        "comprovante da Empresa Teste Ltda paga em 05/10? Foi cerca de R$ 2 mil.\n",
        encoding="utf-8",
    )
    ts = datetime(2026, 11, 4, 10, tzinfo=FUSO).timestamp()
    (pasta / "slack_export.json").write_text(
        '{"messages": [{"pedido_id": "PED-2", "user": "U2", "user_name": "Rui Modelo",'
        f' "ts": "{ts}", "text": "comprovante da Outra Coisa (R$ 10,00)"}}]}}',
        encoding="utf-8",
    )
    (pasta / "emails" / "PED-3.eml").write_text(
        "From: Ana Exemplo <ana@x.example>\nDate: Thu, 05 Nov 2026 09:00:00 -0300\n"
        "Content-Type: text/plain\n\nComprovante da Empresa Teste Ltda?\n\n"
        "Obrigado,\nAna Exemplo\nTech\n",
        encoding="utf-8",
    )
    return base


def test_area_vem_do_cadastro_e_divergencia_e_contada(tmp_path):
    tabela = montar_tabela(_base_sintetica(tmp_path))
    csv, slack, email = tabela.to_dict("records")

    assert (csv["area_cadastro"], csv["area_declarada"]) == ("Tech", "RH")
    assert "area_declarada_diverge_do_cadastro" in csv["defeitos"]
    assert (slack["area_cadastro"], slack["area_declarada"]) == ("RH", None)
    assert slack["area_divergente"] is None
    assert email["area_divergente"] is False

    assert csv["data_mencionada"] == date(2026, 10, 5)
    assert csv["valor_mencionado"] is None
    assert csv["valor_mencionado_min"] == Decimal("1500.00")
    assert "fornecedor_nao_exato_no_cadastro" in slack["defeitos"]
    assert email["texto"].endswith("Tech\n")

    resumo = resumir(tabela)
    assert (resumo["area_divergente"], resumo["com_area_declarada"]) == (1, 2)
    assert resumo["taxa_de_extracao"]["valor"]["percentual"] == 100.0


def test_gabarito_entra_em_coluna_separada_sem_mudar_a_extracao(tmp_path):
    base = _base_sintetica(tmp_path)
    tabela = montar_tabela(base)  # roda sem nenhum arquivo de treino
    gabarito = tmp_path / "respostas.csv"
    gabarito.write_text(
        "id_pedido,acao,protocolo,arquivo,motivo\nPED-2,escalar,,,motivo\n",
        encoding="utf-8",
    )
    com_gabarito = anexar_gabarito(tabela, gabarito)

    assert com_gabarito.drop(columns="gabarito").equals(tabela)
    assert com_gabarito["gabarito"].tolist()[1]["acao"] == "escalar"
    assert com_gabarito["gabarito"].tolist()[1]["protocolo"] is None
    assert com_gabarito["gabarito"].isna().sum() == 2

    pq = pytest.importorskip("pyarrow.parquet")
    saida = tmp_path / "pedidos.parquet"
    gravar_parquet(com_gabarito, saida)
    lida = pq.read_table(saida)
    assert lida.num_rows == 3
    assert str(lida.schema.field("data_hora").type) == (
        "timestamp[us, tz=America/Sao_Paulo]"
    )
    assert str(lida.schema.field("valor_mencionado_min").type) == "decimal128(14, 2)"
