"""Normalização campo a campo.

Funções puras: cada uma devolve o valor normalizado (ou None) e os códigos de
defeito de `docs/qualidade_dados.md`. Nenhuma completa dado que não está no registro.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable
from datetime import date, datetime, timedelta
from decimal import Decimal

from rapidfuzz import fuzz, process

from nextai.parsers.comum import RE_PROTOCOLO

CENTAVO = Decimal("0.01")
VALOR_MUITO_ALTO = Decimal(500_000)  # sinaliza para revisão; não é erro comprovado
LIMIAR_GRAFIA = 85  # só para descrever o defeito; não é o limiar da busca
ORIGEM_DO_SERIAL_EXCEL = date(1899, 12, 30)
MAIOR_SERIAL_EXCEL = 100_000
NOMES_DOS_MESES = ("jan", "fev", "mar", "abr", "mai", "jun") + (
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
)
MESES = {mes: numero for numero, mes in enumerate(NOMES_DOS_MESES, start=1)}
FORMATOS_DE_DATA = (
    r"(?P<a>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})",
    r"(?P<d>\d{2})/(?P<m>\d{2})/(?P<a>\d{4}|\d{2})",
    r"(?P<d>\d{2})-(?P<m>[a-z]{3})-(?P<a>\d{4})",
    r"(?P<a>\d{4})(?P<m>\d{2})(?P<d>\d{2})",
)
RE_CNPJ = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
RE_CONTA = r"\d{3}/\d{4}/\d{5}-\d"


def texto(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def normalizar_protocolo(valor: object, layout: str) -> tuple[str | None, list[str]]:
    protocolo = texto(valor)
    if layout == "txt_largura_fixa" and re.fullmatch(r"PAG\d{10}", protocolo):
        protocolo = f"PAG-{protocolo[3:7]}-{protocolo[7:]}"
    if not protocolo:
        return None, ["protocolo_vazio"]
    if not RE_PROTOCOLO.fullmatch(protocolo):
        return None, ["protocolo_fora_do_padrao"]
    return protocolo, []


def _ler_data(valor: object) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, int | float):
        if not 0 < valor < MAIOR_SERIAL_EXCEL:
            return None
        return ORIGEM_DO_SERIAL_EXCEL + timedelta(days=int(valor))
    for padrao in FORMATOS_DE_DATA:
        if achado := re.fullmatch(padrao, texto(valor)):
            dia, mes, ano = achado["d"], achado["m"], achado["a"]
            try:
                return date(
                    int(ano) + (2000 if len(ano) == 2 else 0),
                    MESES.get(mes) or int(mes),
                    int(dia),
                )
            except ValueError:
                return None
    return None


def normalizar_data(valor: object, referencia: date) -> tuple[date | None, list[str]]:
    """`referencia` é o dia a partir do qual uma data conta como futura."""
    if not texto(valor):
        return None, ["data_vazia"]
    data = _ler_data(valor)
    if data is None:
        return None, ["data_invalida"]
    if data > referencia:
        return data, ["data_no_futuro"]
    if data.year != referencia.year:
        return data, ["data_fora_de_2026"]
    return data, []


def _ler_valor(valor: object, layout: str) -> Decimal | None:
    if isinstance(valor, int | float):
        exato = Decimal(str(valor))
        # Mais de duas casas seria arredondar em silêncio.
        return exato if exato == exato.quantize(CENTAVO) else None
    numero = texto(valor)
    if layout == "txt_largura_fixa":
        return Decimal(int(numero)) / 100 if re.fullmatch(r"-?\d+", numero) else None
    numero = numero.removeprefix("R$").strip()
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+,\d{2}|-?\d+,\d{1,2}", numero):
        return Decimal(numero.replace(".", "").replace(",", "."))
    if re.fullmatch(r"-?\d+(\.\d{1,2})?", numero):
        return Decimal(numero)
    return None


def normalizar_valor(valor: object, layout: str) -> tuple[Decimal | None, list[str]]:
    if not texto(valor):
        return None, ["valor_vazio"]
    lido = _ler_valor(valor, layout)
    if lido is None:
        return None, ["valor_ilegivel"]
    lido = lido.quantize(CENTAVO)
    if lido < 0:
        return lido, ["valor_negativo"]
    if lido == 0:
        return lido, ["valor_zero"]
    if lido >= VALOR_MUITO_ALTO:
        return lido, ["valor_muito_alto"]
    return lido, []


def normalizar_cnpj(valor: object, layout: str) -> tuple[str | None, list[str]]:
    """Só dígitos, depois de tirar espaço e trocar a letra O. Incompleto vira None."""
    bruto = texto(valor)
    if not bruto:
        return None, ["cnpj_vazio"]
    digitos = re.sub(r"\D", "", bruto.replace("O", "0"))
    cnpj = digitos if len(digitos) == 14 else None
    esperado = r"\d{14}" if layout == "txt_largura_fixa" else RE_CNPJ
    if re.fullmatch(esperado, bruto):
        return cnpj, []
    if "O" in bruto:
        return cnpj, ["cnpj_com_letra_o"]
    if " " in bruto:
        return cnpj, ["cnpj_com_espaco"]
    if len(digitos) < 14:
        return cnpj, ["cnpj_incompleto"]
    return cnpj, ["cnpj_formato_diferente"]


def normalizar_centro(
    valor: object, cadastrados: Collection[str]
) -> tuple[str | None, list[str]]:
    """'ccrh01', 'cc-rh-01', 'CC RH 01' e 'RH-01' viram 'CC-RH-01'."""
    bruto = texto(valor)
    if not bruto:
        return None, ["centro_custo_vazio"]
    centro = re.sub(
        r"^(?:CC-?)?([A-Z]+)-?(\d+)$", r"CC-\1-\2", bruto.upper().replace(" ", "")
    )
    if centro not in cadastrados:
        return centro, ["centro_custo_inexistente"]
    return centro, [] if centro == bruto else ["centro_custo_grafia_variante"]


def normalizar_forma(valor: object) -> tuple[str | None, list[str]]:
    bruto = texto(valor)
    if not bruto:
        return None, ["forma_vazia"]
    for chave, forma in (("pix", "PIX"), ("ted", "TED"), ("bol", "BOL")):
        if chave in bruto.lower():
            return forma, [] if bruto == forma else ["forma_com_grafia_variada"]
    return None, ["forma_desconhecida"]


def normalizar_conta(valor: object, layout: str) -> tuple[str | None, list[str]]:
    """Código de barras nunca vai para a coluna normalizada (regra 4)."""
    if layout == "txt_largura_fixa":  # o layout não tem conta
        return None, []
    bruto = texto(valor)
    if not bruto:
        return None, ["conta_vazia"]
    if bruto.startswith("BOL:"):
        return None, []
    if not re.fullmatch(RE_CONTA, bruto):
        return None, ["conta_formato_diferente"]
    return bruto, []


def normalizar_via(valor: object, padrao: int | None) -> tuple[int | None, list[str]]:
    bruto = texto(valor)
    if not bruto:
        return (padrao, []) if padrao else (None, ["via_vazia"])
    if bruto == "segundaVia":
        return 2, []
    if achado := re.fullmatch(r"([12])(ª via)?", bruto):
        return int(achado.group(1)), []
    return None, ["via_desconhecida"]


def normalizar_nome(valor: object) -> str | None:
    """Maiúsculas, sem acento e sem espaços repetidos."""
    sem_acento = (
        unicodedata.normalize("NFKD", texto(valor)).encode("ascii", "ignore").decode()
    )
    return " ".join(sem_acento.upper().split()) or None


def nomes_de_referencia(
    pares: Iterable[tuple[str | None, str | None]], cadastro: dict[str, str]
) -> dict[str, str]:
    """Nome por CNPJ: o do cadastro; fora dele, o mais frequente nos comprovantes."""
    observados: defaultdict[str, Counter] = defaultdict(Counter)
    for cnpj, nome in pares:
        if cnpj and nome and cnpj not in cadastro:
            observados[cnpj][nome] += 1
    referencia = {cnpj: c.most_common(1)[0][0] for cnpj, c in observados.items()}
    referencia.update({cnpj: normalizar_nome(nome) for cnpj, nome in cadastro.items()})
    return referencia


def defeitos_do_nome(
    bruto: object,
    cnpj: str | None,
    referencia: dict[str, str],
    conhecidos: set[str],
    layout: str,
) -> list[str]:
    """Só descreve a diferença para o nome de referência; não altera o registro."""
    original = texto(bruto)
    if not original:
        return ["favorecido_vazio"]
    largura_fixa = layout == "txt_largura_fixa"
    codigos = []
    if original.isupper() and not largura_fixa:
        codigos.append("favorecido_em_caixa_alta")

    nome = normalizar_nome(original) or ""
    esperado = referencia.get(cnpj) if cnpj else None
    if esperado is None:
        if nome not in conhecidos:
            melhor = process.extractOne(nome, conhecidos, scorer=fuzz.ratio)
            parecido = melhor is not None and melhor[1] >= LIMIAR_GRAFIA
            sufixo = "parecido" if parecido else "desconhecido"
            codigos.append(f"favorecido_sem_cnpj_e_nome_{sufixo}")
        return codigos
    if largura_fixa and nome == esperado[:40].strip():
        if len(esperado) > 40:
            codigos.append("favorecido_cortado_em_40")
    elif nome != esperado:
        if esperado.startswith(f"{nome} "):
            codigos.append("favorecido_sem_sufixo_societario")
        elif fuzz.ratio(nome, esperado) >= LIMIAR_GRAFIA:
            codigos.append("favorecido_grafia_diferente")
        else:
            codigos.append("favorecido_outro_nome")
    return codigos
