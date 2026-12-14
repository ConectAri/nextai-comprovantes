"""Parser TXT (três layouts) com dados inventados."""

import pytest

from nextai.parsers.txt import ler_txt

# Montada em tempo de execução para não existir conta no código.
CONTA = f"{0:03d}/{0:04d}/{12345:05d}-6"
CNPJ = "11.111.111/0001-11"
CABECALHO = "protocolo;data;valor;favorecido;cnpj;centro_custo;forma;conta_destino;via"


def _gravar(pasta, *linhas, codificacao="utf-8"):
    arquivo = pasta / "a.txt"
    arquivo.write_bytes("\r\n".join(linhas).encode(codificacao) + b"\n")
    return arquivo


def _linha_pipe(numero):
    return (
        f"01/02/2026|Empresa Teste|{CNPJ}|10,00|PIX|CC-RH-01|"
        f"PAG-2026-{numero:06d}|1|{CONTA}"
    )


def _linha_fixa(numero):
    return (
        f"20260201{1050:013d}11111111000111{'EMPRESA TESTE':40}"
        f"{'CC-RH-01':10}PAG2026{numero:06d} PIX1"
    ).replace("  PIX1", " PIX1")


def test_pipe_ignora_linha_em_branco_e_rodape(tmp_path):
    linhas = (_linha_pipe(1), "", _linha_pipe(2), "TOTAL|2|20.00")
    registros = ler_txt(_gravar(tmp_path, *linhas))
    assert [r.linha for r in registros] == [1, 3]
    assert registros[0].layout == "txt_pipe"
    assert registros[0].campos["conta_destino"] == CONTA


def test_rodape_que_nao_confere_interrompe_a_leitura(tmp_path):
    with pytest.raises(ValueError, match="rodapé declara 2"):
        ler_txt(_gravar(tmp_path, _linha_pipe(1), "TOTAL|2|20.00"))


def test_ponto_e_virgula_recupera_linha_e_le_latin1(tmp_path):
    boa = (
        f"PAG-2026-000001;01/02/2026;10,00;Comércio Teste;{CNPJ};CC-RH-01;PIX;{CONTA};1"
    )
    colada = boa.replace("01/02/2026;10,00", "01/02/202610,00")
    perdida = "PAG-2026-000002;01/02/2026"
    linhas = (CABECALHO, boa, CABECALHO, colada, perdida)
    primeiro, recuperado, incompleto = ler_txt(
        _gravar(tmp_path, *linhas, codificacao="latin-1")
    )
    assert primeiro.campos["favorecido"] == "Comércio Teste"
    assert recuperado.campos["data"] == "01/02/2026"
    assert recuperado.defeitos == ("txt_delimitador_faltando",)
    assert not recuperado.incompleto
    assert incompleto.incompleto
    assert "txt_linha_irrecuperavel" in incompleto.defeitos


def test_largura_fixa_marca_linha_cortada_e_os_campos_atingidos(tmp_path):
    inteira = _linha_fixa(1)
    assert len(inteira) == 103
    completo, cortado = ler_txt(_gravar(tmp_path, inteira, inteira[:61]))
    assert completo.campos["protocolo"] == "PAG2026000001"
    assert completo.campos["conta_destino"] is None
    assert not completo.incompleto and not completo.cortados
    assert cortado.incompleto
    assert cortado.defeitos == ("txt_largura_diferente_de_103",)
    assert {"favorecido", "protocolo", "via"} <= cortado.cortados
    assert "valor" not in cortado.cortados
