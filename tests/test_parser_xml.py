"""Parser XML com dados inventados."""

import pytest

from nextai.parsers.xml import ler_xml

V2 = (
    '<Registro protocolo="PAG-2026-000002" data="02/02/2026" vlr="20,00" forma="TED"'
    ' via="2"><Fav cnpj="11.111.111/0001-11">A & B</Fav><CC>CC-RH-01</Registro>'
)
V1 = (
    "<pagamento><protocolo>PAG-2026-000001</protocolo>"
    "<dataPagamento>2026-02-01</dataPagamento><valor>10.50</valor><tipo>PIX</tipo>"
    "<favorecido><nome>Empresa Teste</nome><cnpj>11.111.111/0001-11</cnpj></favorecido>"
    '<segundaVia emitidoEm="03/02/2026"/></pagamento>'
)
TRUNCADO = '<Registro protocolo="PAG-2026-000003" data="03/0'


def _gravar(pasta, *registros):
    arquivo = pasta / "a.xml"
    arquivo.write_text("<Lote>\n" + "\n".join(registros), encoding="utf-8")
    return arquivo


def test_le_os_dois_layouts_conserta_defeitos_e_marca_truncado(tmp_path):
    v1, v2, truncado = ler_xml(_gravar(tmp_path, V1, V2, TRUNCADO))

    assert (v1.layout, v1.linha, v1.campos["valor"]) == ("xml_v1", 2, "10.50")
    assert v1.campos["via"] == "segundaVia"
    assert not v1.defeitos and not v1.incompleto

    assert (v2.layout, v2.linha, v2.campos["favorecido"]) == ("xml_v2", 3, "A & B")
    assert v2.campos["centro_custo"] == "CC-RH-01"
    assert v2.defeitos == ("xml_e_comercial_sem_escape", "xml_tag_sem_fechamento")

    assert truncado.incompleto
    assert truncado.defeitos == ("xml_registro_truncado",)
    assert truncado.campos["protocolo"] == "PAG-2026-000003"
    assert truncado.campos["data"] is None


def test_falha_em_vez_de_descartar_texto_desconhecido(tmp_path):
    with pytest.raises(ValueError, match="texto inesperado"):
        ler_xml(_gravar(tmp_path, V1 + "<outro/>"))
