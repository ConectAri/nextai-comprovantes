"""Parser dos comprovantes em XML (layouts v1 `<pagamento>` e v2 `<Registro>`).

Lê registro a registro porque há arquivos que um parser XML rejeita inteiros.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from pathlib import Path

from lxml import etree

from nextai.parsers.comum import RegistroBruto, campos_so_com_protocolo, decodificar

RE_INICIO = re.compile(r"<(?:pagamento>|Registro )")
RE_FIM_DA_RAIZ = re.compile(r"</(?:comprovantes|Lote|lote)>")
RE_E_COMERCIAL = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)")
# Elementos de texto dos dois layouts; usados para consertar tag sem fechamento.
TAGS_DE_TEXTO = (
    "protocolo|dataPagamento|valor|tipo|nome|cnpj|centroCusto|descricao|autenticacao|"
    "codigoBarras|Fav|CC|CodBarras|Obs"
)
RE_TAG_ABERTA = re.compile(
    rf"<({TAGS_DE_TEXTO})(\s[^>]*?)?(?<!/)>([^<]*?)(\s*)<(?!/\1>)"
)


def consertar(bloco: str) -> tuple[str, list[str]]:
    """Escapa `&` literal e fecha tags abertas. Devolve o texto e os defeitos."""
    defeitos = []
    escapado = RE_E_COMERCIAL.sub("&amp;", bloco)
    if escapado != bloco:
        defeitos.append("xml_e_comercial_sem_escape")
    fechado = RE_TAG_ABERTA.sub(r"<\1\2>\3</\1>\4<", escapado)
    if fechado != escapado:
        defeitos.append("xml_tag_sem_fechamento")
    return fechado, defeitos


def _destino(
    conta: etree._Element | None, atributos: tuple[str, ...], barras: str | None
) -> str | None:
    if conta is not None:
        return "/".join(conta.get(a) or "" for a in atributos)
    return f"BOL:{barras}" if barras else None


def _campos_v1(el: etree._Element) -> dict[str, object]:
    return {
        "protocolo": el.findtext("protocolo"),
        "data": el.findtext("dataPagamento"),
        "valor": el.findtext("valor"),
        "favorecido": el.findtext("favorecido/nome"),
        "cnpj": el.findtext("favorecido/cnpj"),
        "centro_custo": el.findtext("centroCusto"),
        "forma": el.findtext("tipo"),
        "conta_destino": _destino(
            el.find("contaDestino"),
            ("banco", "agencia", "conta"),
            el.findtext("codigoBarras"),
        ),
        "via": "segundaVia" if el.find("segundaVia") is not None else None,
    }


def _campos_v2(el: etree._Element) -> dict[str, object]:
    fav = el.find("Fav")
    return {
        "protocolo": el.get("protocolo"),
        "data": el.get("data"),
        "valor": el.get("vlr"),
        "favorecido": None if fav is None else fav.text,
        "cnpj": None if fav is None else fav.get("cnpj"),
        "centro_custo": el.findtext("CC"),
        "forma": el.get("forma"),
        "conta_destino": _destino(
            el.find("Conta"), ("b", "a", "c"), el.findtext("CodBarras")
        ),
        "via": el.get("via"),
    }


def _ler_registro(trecho: str, arquivo: str, linha: int) -> RegistroBruto:
    v1 = trecho.startswith("<pagamento>")
    layout = "xml_v1" if v1 else "xml_v2"
    fecho = "</pagamento>" if v1 else "</Registro>"
    posicao = trecho.find(fecho)

    def incompleto(bloco: str, defeitos: list[str]) -> RegistroBruto:
        return RegistroBruto(
            arquivo,
            linha,
            "xml",
            layout,
            campos_so_com_protocolo(bloco),
            defeitos=tuple(defeitos),
            incompleto=True,
        )

    if posicao < 0:
        return incompleto(trecho, ["xml_registro_truncado"])

    bloco = trecho[: posicao + len(fecho)]
    sobra = trecho[posicao + len(fecho) :].strip()
    if sobra and not RE_FIM_DA_RAIZ.fullmatch(sobra):
        raise ValueError(f"{arquivo}, linha {linha}: texto inesperado entre registros")

    defeitos: list[str] = []
    try:
        elemento = etree.fromstring(bloco)
    except etree.XMLSyntaxError:
        consertado, defeitos = consertar(bloco)
        try:
            elemento = etree.fromstring(consertado)
        except etree.XMLSyntaxError:
            return incompleto(bloco, [*defeitos, "xml_registro_irrecuperavel"])

    return RegistroBruto(
        arquivo,
        linha,
        "xml",
        layout,
        (_campos_v1 if v1 else _campos_v2)(elemento),
        defeitos=tuple(defeitos),
        via_padrao=1,
    )


def ler_xml(caminho: Path) -> list[RegistroBruto]:
    texto = decodificar(caminho.read_bytes())
    inicios_de_linha = [0] + [m.end() for m in re.finditer("\n", texto)]
    inicios = [m.start() for m in RE_INICIO.finditer(texto)]
    if not inicios:
        raise ValueError(f"{caminho.name}: nenhum registro reconhecido")
    return [
        _ler_registro(
            texto[inicio:fim], caminho.name, bisect_right(inicios_de_linha, inicio)
        )
        for inicio, fim in zip(inicios, [*inicios[1:], len(texto)])
    ]
