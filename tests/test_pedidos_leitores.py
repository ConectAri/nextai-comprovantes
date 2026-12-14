"""Um leitor por origem, com pedidos inventados."""

from datetime import datetime

from nextai.pedidos.comum import FUSO
from nextai.pedidos.leitor_csv import ler_csv
from nextai.pedidos.leitor_eml import ler_eml
from nextai.pedidos.leitor_slack import ler_slack


def test_csv(tmp_path):
    arquivo = tmp_path / "pedidos.csv"
    arquivo.write_text(
        "id_pedido,data_hora,solicitante,email,area,texto\n"
        'PED-1,2026-11-03 09:15,Ana Exemplo,Ana@X.example,Tech,"Oi, tudo bem?"\n',
        encoding="utf-8",
    )
    (pedido,) = ler_csv(arquivo)
    assert pedido.data_hora == datetime(2026, 11, 3, 9, 15, tzinfo=FUSO)
    assert (pedido.email, pedido.area_declarada) == ("ana@x.example", "Tech")
    assert pedido.corpo == pedido.texto == "Oi, tudo bem?"


def test_slack_converte_o_horario_para_sao_paulo(tmp_path):
    # 01:30 UTC do dia 4 ainda é dia 3 em São Paulo.
    ts = datetime.fromisoformat("2026-11-04T01:30:00+00:00").timestamp()
    arquivo = tmp_path / "slack.json"
    arquivo.write_text(
        '{"channel": "c", "messages": [{"pedido_id": "PED-2", "user": "U1", '
        f'"user_name": "Ana Exemplo", "ts": "{ts:.6f}", "text": "oi"}}]}}',
        encoding="utf-8",
    )
    (pedido,) = ler_slack(arquivo)
    assert pedido.data_hora.date().day == 3
    assert (pedido.id_slack, pedido.email, pedido.area_declarada) == ("U1", None, None)


def test_eml_repara_o_remetente_e_separa_a_assinatura(tmp_path):
    arquivo = tmp_path / "PED-3.eml"
    # Acento cru no cabeçalho, sem codificação, como em parte da base.
    arquivo.write_bytes(
        (
            "From: José Exemplo <jose@x.example>\n"
            "Date: Tue, 03 Nov 2026 09:15:00 -0300\n"
            "MIME-Version: 1.0\n"
            'Content-Type: text/plain; charset="utf-8"\n\n'
            "Olá, time,\n\nPreciso do comprovante.\n\nObrigado,\nJosé Exemplo\nRH\n"
        ).encode()
    )
    pedido = ler_eml(arquivo)
    assert (pedido.id_pedido, pedido.nome) == ("PED-3", "José Exemplo")
    assert (pedido.nome_assinatura, pedido.area_declarada) == ("José Exemplo", "RH")
    assert "Exemplo" not in pedido.corpo and "Preciso" in pedido.corpo
    assert "Obrigado" in pedido.texto
    assert pedido.data_hora == datetime(2026, 11, 3, 9, 15, tzinfo=FUSO)
