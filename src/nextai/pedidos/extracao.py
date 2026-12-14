"""Extração dos campos do texto do pedido, só com regex e regras (D-007).

Funções puras. O que não dá para extrair com segurança fica nulo e vira um código
em `defeitos`; nada é adivinhado.
"""

from __future__ import annotations

import re
from calendar import monthrange
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from nextai.parsers.normalizacao import normalizar_nome

CENTAVO = Decimal("0.01")

# ------------------------------------------------------------------ valor (D-019)

RE_VALOR = re.compile(
    r"(?P<marcador>\b(?:uns|umas|cerca de|aproximadamente|mais ou menos|em torno de|"
    r"por volta de|quase)\s+)?"
    r"(?P<alvo>(?P<moeda>R\$[ \t]*)?(?<![\d/.,-])"
    r"(?P<numero>(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?)(?![\d/-])"
    r"(?P<escala>[ \t]*(?:mil|milhão|milhões|k)\b)?)",
    re.IGNORECASE,
)
ESCALAS = {"mil": 1_000, "k": 1_000, "milhão": 1_000_000, "milhões": 1_000_000}


@dataclass(frozen=True)
class Valor:
    inicio: int
    fim: int
    original: str
    minimo: Decimal
    maximo: Decimal
    aproximado: bool


def extrair_valores(texto: str) -> list[Valor]:
    """Aproximado vira faixa: o valor dito ± meia unidade do último dígito escrito."""
    valores = []
    for achado in RE_VALOR.finditer(texto):
        numero, escala = achado["numero"], (achado["escala"] or "").strip().lower()
        if not (achado["moeda"] or escala or "," in numero):
            continue  # inteiro solto: dia, quantidade etc.
        fator = ESCALAS.get(escala, 1)
        valor = Decimal(numero.replace(".", "").replace(",", ".")) * fator
        aproximado = bool(achado["marcador"] or escala)
        casas = len(numero.partition(",")[2])
        meia_unidade = Decimal("0.5").scaleb(-casas) * fator
        folga = meia_unidade if aproximado else Decimal(0)
        valores.append(
            Valor(
                *achado.span("alvo"),
                original=(achado["marcador"] or "") + achado["alvo"],
                minimo=(valor - folga).quantize(CENTAVO),
                maximo=(valor + folga).quantize(CENTAVO),
                aproximado=aproximado,
            )
        )
    return valores


# ------------------------------------------------------------------ data (D-016 a D-018)

MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "março": 3,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}
_MES = "|".join(MESES)
DIAS_ATRAS = {"hoje": 0, "ontem": 1, "anteontem": 2}
# A ordem importa: o que um padrão consome não é visto pelos seguintes.
PADROES_DE_DATA = tuple(
    (tipo, re.compile(padrao, re.IGNORECASE))
    for tipo, padrao in (
        ("iso", r"\b(?P<a>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})\b"),
        ("dma", r"\b(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<a>\d{4}|\d{2})\b"),
        ("competencia", r"(?<![\d/])(?P<m>\d{1,2})/(?P<a>\d{4})\b"),
        ("dm", r"(?<![\d/])(?P<d>\d{1,2})/(?P<m>\d{1,2})(?![\d/])"),
        (
            "extenso",
            rf"\b(?P<d>\d{{1,2}})º?\s+de\s+(?P<m>{_MES})\b(?:\s+de\s+(?P<a>\d{{4}}))?",
        ),
        (
            "nao_suportada",
            (
                r"\b(?:semana passada|m[êe]s passado|dia \d{1,2}|"
                r"(?:segunda|terça|quarta|quinta|sexta)(?:-feira| passada))\b"
            ),
        ),
        (
            "mes",
            rf"\b(?:de|em|a)\s+(?P<alvo>(?P<m>{_MES})\b(?:\s+de\s+(?P<a>\d{{4}}))?)",
        ),
        ("relativa", rf"\b(?P<r>{'|'.join(DIAS_ATRAS)})\b"),
    )
)


@dataclass(frozen=True)
class Data:
    inicio: int
    fim: int
    original: str
    minima: date | None
    maxima: date | None
    tipo: str  # dia, dia_sem_ano, relativa, mes ou competencia
    defeitos: tuple[str, ...] = ()


def _interpretar(
    tipo: str, achado: re.Match, pedido: date
) -> tuple[date | None, date | None, str, list[str]]:
    """Devolve (mínima, máxima, tipo de data, defeitos)."""
    if tipo == "nao_suportada":
        return None, None, "relativa", ["data_relativa_nao_suportada"]
    if tipo == "relativa":
        dia = pedido - timedelta(days=DIAS_ATRAS[achado["r"].lower()])
        return dia, dia, "relativa", ["data_relativa"]

    partes = achado.groupdict()
    mes = MESES.get(partes["m"].lower()) or int(partes["m"])
    dia = int(partes["d"]) if partes.get("d") else None
    ano, defeitos = partes.get("a"), []
    if ano:
        ano = int(ano) + (2000 if len(ano) == 2 else 0)
    else:
        # Sem ano: a ocorrência mais recente que não passa da data do pedido.
        ano = pedido.year
        defeitos.append("data_sem_ano")
        if (mes, dia or 1) > (pedido.month, pedido.day if dia else 1):
            ano -= 1
            defeitos.append("data_atribuida_ao_ano_anterior")
    try:
        if dia is None:
            minima = date(ano, mes, 1)
            maxima = date(ano, mes, monthrange(ano, mes)[1])
        else:
            minima = maxima = date(ano, mes, dia)
    except ValueError:
        return None, None, "dia", ["data_invalida"]
    if minima > pedido:
        defeitos.append("data_posterior_ao_pedido")
    if tipo == "competencia":
        return minima, maxima, "competencia", defeitos
    if dia is None:
        return minima, maxima, "mes", defeitos
    return minima, maxima, "dia" if partes.get("a") else "dia_sem_ano", defeitos


def extrair_datas(texto: str, pedido: date) -> list[Data]:
    """`pedido` é a data do pedido: base das datas relativas e sem ano."""
    datas, restante = [], texto
    for tipo, padrao in PADROES_DE_DATA:
        for achado in padrao.finditer(restante):
            alvo = "alvo" if "alvo" in padrao.groupindex else 0
            inicio, fim = achado.span(alvo)
            minima, maxima, rotulo, defeitos = _interpretar(tipo, achado, pedido)
            datas.append(
                Data(
                    inicio,
                    fim,
                    texto[inicio:fim],
                    minima,
                    maxima,
                    rotulo,
                    tuple(defeitos),
                )
            )
            restante = restante[:inicio] + "\0" * (fim - inicio) + restante[fim:]
    return datas


# ------------------------------------------------------------------ fornecedor (D-020)

# Nome de fornecedor começa com maiúscula; "da folha", "para a prestação" não casam.
RE_FORNECEDOR = re.compile(
    r"\b(?i:da|do|para a|para o|para|pra|pro|fornecedor)\s+"
    r"(?P<nome>[A-ZÀ-Ý][^?!;,(«\n]*?)"
    r"(?=\s*(?:[?!;,(«\n]|$)|\s+(?i:de|do|em)\s+«D"
    r"|(?<!\.A)\.\s+[A-ZÀ-Ý]|(?<=S\.A\.)\s+[A-ZÀ-Ý]"  # fim de frase
    r"|\s+(?i:referente|paga em|pago em|que saiu|feito em)\b)"
)


def _mascarar(texto: str, trechos: list[tuple[int, int, str]]) -> str:
    """Troca cada trecho por um marcador, do fim para o começo."""
    for inicio, fim, marcador in sorted(trechos, reverse=True):
        texto = texto[:inicio] + marcador + texto[fim:]
    return texto


def extrair_fornecedores(mascarado: str, ignorar: AbstractSet[str]) -> list[str]:
    """Menções distintas, como escritas. `ignorar`: nomes de área normalizados."""
    nomes: dict[str, str] = {}
    for achado in RE_FORNECEDOR.finditer(mascarado):
        nome = achado["nome"].strip()
        if nome.endswith(".") and not nome.upper().endswith("S.A."):
            nome = nome[:-1]
        chave = normalizar_nome(nome)
        if chave and chave not in ignorar:
            nomes.setdefault(chave, nome)
    return list(nomes.values())


# ------------------------------------------------------------------ forma e folha

RE_FORMA = re.compile(r"\b(pix|ted|boleto)\b", re.IGNORECASE)
RE_FOLHA = re.compile(r"\bfolha\b", re.IGNORECASE)
FORMAS = {"pix": "PIX", "ted": "TED", "boleto": "BOL"}


# ------------------------------------------------------------------ junção


@dataclass(frozen=True)
class Extraido:
    fornecedor: str | None
    fornecedor_original: str | None
    data_min: date | None
    data_max: date | None
    data_tipo: str | None
    data_original: str | None
    valor_min: Decimal | None
    valor_max: Decimal | None
    valor_aproximado: bool
    valor_original: str | None
    forma: str | None
    forma_original: str | None
    menciona_folha: bool
    defeitos: tuple[str, ...]


def extrair(
    texto: str, pedido: date, areas: AbstractSet[str] = frozenset()
) -> Extraido:
    """Mais de uma menção diferente do mesmo campo deixa o campo nulo."""
    defeitos: list[str] = []
    valores = extrair_valores(texto)
    datas = extrair_datas(texto, pedido)
    mascarado = _mascarar(
        texto,
        [(v.inicio, v.fim, "«V»") for v in valores]
        + [(d.inicio, d.fim, "«D»") for d in datas],
    )
    nomes = extrair_fornecedores(mascarado, areas)
    nome = nomes[0] if len(nomes) == 1 else None
    if len(nomes) > 1:
        defeitos.append("varios_fornecedores")
    sem_nome = mascarado.replace(nome, "") if nome else mascarado

    valor = None
    if len({(v.minimo, v.maximo) for v in valores}) == 1:
        valor = valores[0]
        if valor.aproximado:
            defeitos.append("valor_aproximado")
    elif valores:
        defeitos.append("varios_valores")

    data = None
    for achada in datas:
        defeitos.extend(achada.defeitos)
    if len({(d.minima, d.maxima) for d in datas}) == 1:
        data = datas[0] if datas[0].minima else None
    elif datas:
        defeitos.append("varias_datas")

    formas = {FORMAS[f.lower()]: f for f in RE_FORMA.findall(sem_nome)}
    if len(formas) > 1:
        defeitos.append("varias_formas")
    forma, forma_original = (
        next(iter(formas.items())) if len(formas) == 1 else (None,) * 2
    )

    folha = bool(RE_FOLHA.search(sem_nome))
    if not nome and not folha and not nomes:
        defeitos.append("fornecedor_nao_extraido")
    if re.search(r"\d", sem_nome):
        defeitos.append("numero_nao_extraido")

    return Extraido(
        fornecedor=normalizar_nome(nome),
        fornecedor_original=nome,
        data_min=data.minima if data else None,
        data_max=data.maxima if data else None,
        data_tipo=data.tipo if data else None,
        data_original="; ".join(d.original for d in datas) or None,
        valor_min=valor.minimo if valor else None,
        valor_max=valor.maximo if valor else None,
        valor_aproximado=bool(valor and valor.aproximado),
        valor_original="; ".join(v.original for v in valores) or None,
        forma=forma,
        forma_original=forma_original,
        menciona_folha=folha,
        defeitos=tuple(dict.fromkeys(defeitos)),
    )
