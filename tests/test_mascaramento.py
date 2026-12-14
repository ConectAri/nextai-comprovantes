"""Respostas e guarda da regra 4. Contas e códigos são montados na hora."""

from datetime import date
from decimal import Decimal

import pytest

from nextai import mascaramento as m

CONTA = f"{0:03d}/{0:04d}/{12345:05d}-6"
BARRAS = "7" * 47
LINHA_DIGITAVEL = " ".join(["7" * 5 + "." + "7" * 5] * 3)


@pytest.mark.parametrize(
    "resposta",
    [
        m.resposta_de_envio("Alfa Ltda", date(2026, 3, 10), Decimal("1234567.8")),
        m.resposta_de_pergunta("a data do pagamento"),
        m.RESPOSTA_DE_ESCALADA,
    ],
    ids=["enviar", "pedir_informacao", "escalar"],
)
def test_cada_tipo_de_resposta_tem_ate_cinco_linhas_e_passa_na_guarda(resposta):
    assert len(resposta.splitlines()) <= 5
    assert m.reprovar(resposta) is None


def test_data_e_valor_no_formato_brasileiro():
    assert m.formatar_data(date(2026, 3, 9)) == "09/03/2026"
    assert m.formatar_valor(Decimal("1234567.8")) == "R$ 1.234.567,80"


@pytest.mark.parametrize(
    "vazamento",
    [
        CONTA,
        BARRAS,
        LINHA_DIGITAVEL,
        f"conta {12345:05d}-6",
        CONTA.replace("/", " "),
        f"R$ {BARRAS},00",
    ],
)
def test_guarda_reprova_conta_e_codigo_de_barras(vazamento):
    resposta = f"Olá!\nDestino: {vazamento}\nObrigado!"

    assert m.reprovar(resposta) == "sequência longa de dígitos"


def test_guarda_aceita_os_quatro_ultimos_digitos():
    assert m.reprovar("Conta final 3456.") is None


def test_guarda_reprova_mais_de_cinco_linhas():
    assert m.reprovar("\n".join("abcdef")) == "mais de 5 linhas"
