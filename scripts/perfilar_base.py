"""Perfila a base de comprovantes (somente leitura) e grava um relatório em JSON.

Uso: python scripts/perfilar_base.py [--base DIR] [--saida ARQUIVO]

Não é o parser final: extrai os campos crus só para contar registros e anomalias.
Nenhum dado bancário completo é impresso ou gravado.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import unicodedata
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import openpyxl
from lxml import etree
from rapidfuzz import fuzz, process

TOTAL_ESPERADO = 150_000
DATA_DE_REFERENCIA = date(2026, 12, 14)  # datas posteriores são tratadas como "futuras"
LARGURA_FIXA = 103
VALOR_MUITO_ALTO = Decimal(500_000)  # sinaliza para revisão; não é erro comprovado
LIMIAR_GRAFIA = 85  # só para descrever divergências de nome; não é o limiar da busca

CAMPOS = (
    "protocolo",
    "data",
    "valor",
    "favorecido",
    "cnpj",
    "centro_custo",
    "forma",
    "conta_destino",
    "via",
)
ORDEM_PIPE = (
    "data",
    "favorecido",
    "cnpj",
    "valor",
    "forma",
    "centro_custo",
    "protocolo",
    "via",
    "conta_destino",
)
FATIAS_LARGURA_FIXA = {
    "data": slice(0, 8),
    "valor": slice(8, 21),
    "cnpj": slice(21, 35),
    "favorecido": slice(35, 75),
    "centro_custo": slice(75, 85),
    "protocolo": slice(85, 99),
    "forma": slice(99, 102),
    "via": slice(102, 103),
}
COLUNAS_EXCEL = {
    "protocolo": "protocolo",
    "id": "protocolo",
    "data": "data",
    "dt. pagamento": "data",
    "valor": "valor",
    "valor (r$)": "valor",
    "favorecido": "favorecido",
    "fornecedor": "favorecido",
    "cnpj": "cnpj",
    "cnpj/cpf": "cnpj",
    "centro de custo": "centro_custo",
    "c. custo": "centro_custo",
    "forma": "forma",
    "meio de pagamento": "forma",
    "conta destino": "conta_destino",
    "dados bancários": "conta_destino",
    "via": "via",
    "emissão": "via",
    "data_pgto": "data",
    "vlr": "valor",
    "razao_social": "favorecido",
    "cc": "centro_custo",
    "tipo": "forma",
    "destino": "conta_destino",
}
MESES = {
    m: i
    for i, m in enumerate(
        [
            "jan",
            "fev",
            "mar",
            "abr",
            "mai",
            "jun",
            "jul",
            "ago",
            "set",
            "out",
            "nov",
            "dez",
        ],
        start=1,
    )
}

RE_PROTOCOLO = re.compile(r"PAG-\d{4}-\d{6}")
RE_RODAPE_TXT = re.compile(r"(?:TOTAL[|;](\d+)[|;](-?\d+\.\d{2})|9{8}TOTAL (\d+))")
RE_CNPJ = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
RE_DATA = r"(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/(?:\d{4}|\d{2})|\d{2}-[a-z]{3}-\d{4})"
RE_VALOR = r"(?:R\$ ?)?-?(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d+(?:[.,]\d{1,2})?)"
# Elementos de texto dos layouts v1/v2; usados para consertar tag sem fechamento.
TAGS_DE_TEXTO = (
    "protocolo|dataPagamento|valor|tipo|nome|cnpj|centroCusto|descricao|autenticacao|"
    "codigoBarras|Fav|CC|CodBarras|Obs"
)
RE_TAG_ABERTA = re.compile(
    rf"<({TAGS_DE_TEXTO})(\s[^>]*?)?(?<!/)>([^<]*?)(\s*)<(?!/\1>)"
)
VALIDADORES = {
    "protocolo": re.compile(rf"(?:{RE_PROTOCOLO.pattern})?"),
    "data": re.compile(rf"(?:{RE_DATA})?"),
    "valor": re.compile(rf"(?:{RE_VALOR})?"),
    "favorecido": re.compile(r"(?!R\$)[^\d|;]*"),
    "cnpj": re.compile(r"(?:\d{2}\.[\dO]{3}\.[\dO]{3}/ ?[\dO]{4}-\d{1,2})?"),
    "centro_custo": re.compile(r"(?:(?i:cc)[- ]?[A-Za-z]{2,3}[- ]?\d{2})?"),
    "forma": re.compile(r"[^\d|;]*"),
    "conta_destino": re.compile(r"(?:\d{3}/\d{4}/\d+-\d|BOL:\d+)?"),
    "via": re.compile(r"\d?"),
}

# Padrões que nunca podem aparecer em uma saída.
RE_VAZAMENTO = (
    re.compile(r"\b\d{3}/\d{4}/\d{4,}-?\d\b"),  # conta completa
    re.compile(r"\d{20,}"),  # código de barras
)


@dataclass
class Registro:
    arquivo: str
    local: str
    formato: str
    layout: str
    campos: dict[str, object]


@dataclass
class Anomalia:
    casos: int = 0
    arquivos: Counter = field(default_factory=Counter)
    exemplos: list[dict[str, str]] = field(default_factory=list)


class Coletor:
    """Acumula contagem, arquivos e até 2 exemplos (de arquivos distintos) por anomalia."""

    def __init__(self) -> None:
        self.itens: defaultdict[str, Anomalia] = defaultdict(Anomalia)

    def add(self, codigo: str, arquivo: str, local: str, trecho: str) -> None:
        item = self.itens[codigo]
        item.casos += 1
        item.arquivos[arquivo] += 1
        if len(item.exemplos) < 2 and all(
            e["arquivo"] != arquivo for e in item.exemplos
        ):
            exemplo = {
                "arquivo": arquivo,
                "local": local,
                "trecho": mascarar_texto(trecho),
            }
            item.exemplos.append(exemplo)

    def exportar(self) -> dict[str, dict]:
        return {
            codigo: {
                "casos": item.casos,
                "n_arquivos": len(item.arquivos),
                "arquivos": dict(sorted(item.arquivos.items())),
                "exemplos": item.exemplos,
            }
            for codigo, item in sorted(self.itens.items())
        }


# ---------------------------------------------------------------- mascaramento


def mascarar_conta(texto: str) -> str:
    """Mantém no máximo os 4 últimos dígitos; código de barras é omitido."""
    if texto.startswith("BOL:") or len(re.sub(r"\D", "", texto)) >= 20:
        return "[código de barras omitido]"
    visiveis = 4
    saida: list[str] = []
    for caractere in reversed(texto):
        if caractere.isdigit():
            saida.append(caractere if visiveis > 0 else "*")
            visiveis -= 1
        else:
            saida.append(caractere)
    return "".join(reversed(saida))


def mascarar_texto(texto: str) -> str:
    """Mascara conta, código de barras, CNPJ, protocolo e autenticação em um trecho livre."""
    texto = re.sub(r"BOL:\d+|\d{20,}", "[código de barras omitido]", texto)
    texto = re.sub(
        r"\b\d{3}/\d{4}/\d+-?\d\b", lambda m: mascarar_conta(m.group()), texto
    )
    texto = re.sub(RE_CNPJ, "**.***.***/****-**", texto)
    texto = re.sub(r"(PAG-?\d{4}-?)\d{3}(\d{3})", r"\1***\2", texto)
    return re.sub(r"\b(?=[0-9A-F]*[A-F])[0-9A-F]{16}\b", "[autenticação]", texto)


def verificar_sem_vazamento(texto: str) -> None:
    for padrao in RE_VAZAMENTO:
        if padrao.search(texto):
            raise ValueError(
                "saída contém possível dado bancário completo; nada foi gravado"
            )


# ---------------------------------------------------------------- leitura


def decodificar(dados: bytes) -> tuple[str, str]:
    if dados.startswith(b"\xef\xbb\xbf"):
        return dados.decode("utf-8-sig"), "utf-8 com BOM"
    if dados.isascii():
        return dados.decode("ascii"), "ascii"
    try:
        return dados.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    # Só o cp1252 tem caracteres imprimíveis entre 0x80 e 0x9F.
    if any(0x80 <= byte <= 0x9F for byte in dados):
        return dados.decode("cp1252"), "cp1252"
    return dados.decode("latin-1"), "latin-1/cp1252"


def fim_de_linha(dados: bytes) -> str:
    crlf, lf = dados.count(b"\r\n"), dados.count(b"\n")
    if crlf == 0:
        return "LF"
    return "CRLF" if crlf == lf else "misto"


def _consertar_xml(bloco: str) -> tuple[str, list[str]]:
    defeitos = []
    novo = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+);)", "&amp;", bloco)
    if novo != bloco:
        defeitos.append("xml_e_comercial_sem_escape")
    bloco = novo
    novo = RE_TAG_ABERTA.sub(r"<\1\2>\3</\1>\4<", bloco)
    if novo != bloco:
        defeitos.append("xml_tag_sem_fechamento")
    return novo, defeitos


def _campos_xml_v1(el: etree._Element) -> dict[str, object]:
    conta = el.find("contaDestino")
    barras = el.findtext("codigoBarras")
    if conta is not None:
        destino = f"{conta.get('banco')}/{conta.get('agencia')}/{conta.get('conta')}"
    else:
        destino = f"BOL:{barras}" if barras else None
    return {
        "protocolo": el.findtext("protocolo"),
        "data": el.findtext("dataPagamento"),
        "valor": el.findtext("valor"),
        "favorecido": el.findtext("favorecido/nome"),
        "cnpj": el.findtext("favorecido/cnpj"),
        "centro_custo": el.findtext("centroCusto"),
        "forma": el.findtext("tipo"),
        "conta_destino": destino,
        "via": "2" if el.find("segundaVia") is not None else "1",
    }


def _campos_xml_v2(el: etree._Element) -> dict[str, object]:
    conta = el.find("Conta")
    barras = el.findtext("CodBarras")
    if conta is not None:
        destino = f"{conta.get('b')}/{conta.get('a')}/{conta.get('c')}"
    else:
        destino = f"BOL:{barras}" if barras else None
    fav = el.find("Fav")
    return {
        "protocolo": el.get("protocolo"),
        "data": el.get("data"),
        "valor": el.get("vlr"),
        "favorecido": None if fav is None else fav.text,
        "cnpj": None if fav is None else fav.get("cnpj"),
        "centro_custo": el.findtext("CC"),
        "forma": el.get("forma"),
        "conta_destino": destino,
        "via": el.get("via", "1"),
    }


def ler_xml(caminho: Path, coletor: Coletor) -> tuple[dict, list[Registro]]:
    dados = caminho.read_bytes()
    texto, codificacao = decodificar(dados)
    nome = caminho.name
    inicios_de_linha = [0] + [m.end() for m in re.finditer("\n", texto)]
    inicios = [m.start() for m in re.finditer(r"<(?:pagamento>|Registro )", texto)]
    registros: list[Registro] = []
    fora = 0

    for inicio, fim in zip(inicios, [*inicios[1:], len(texto)]):
        trecho = texto[inicio:fim]
        linha = bisect_right(inicios_de_linha, inicio)
        local = f"linha {linha}"
        v1 = trecho.startswith("<pagamento>")
        fecho = "</pagamento>" if v1 else "</Registro>"
        posicao = trecho.find(fecho)
        campos: dict[str, object] = dict.fromkeys(CAMPOS)

        if posicao < 0:
            coletor.add("xml_registro_truncado", nome, local, trecho.strip()[:40])
            fora += 1
            achado = RE_PROTOCOLO.search(trecho)
            campos["protocolo"] = achado.group() if achado else None
        else:
            bloco = trecho[: posicao + len(fecho)]
            sobra = trecho[posicao + len(fecho) :].strip()
            if sobra and not re.fullmatch(r"</(?:comprovantes|Lote|lote)>", sobra):
                coletor.add("xml_texto_entre_registros", nome, local, sobra[:60])
                fora += 1
            try:
                elemento = etree.fromstring(bloco)
            except etree.XMLSyntaxError:
                consertado, defeitos = _consertar_xml(bloco)
                for defeito in defeitos:
                    coletor.add(
                        defeito, nome, local, _resumo_defeito_xml(bloco, defeito)
                    )
                fora += 1
                try:
                    elemento = etree.fromstring(consertado)
                except etree.XMLSyntaxError as erro:
                    coletor.add("xml_registro_irrecuperavel", nome, local, erro.msg)
                    elemento = None
            if elemento is not None:
                campos = (_campos_xml_v1 if v1 else _campos_xml_v2)(elemento)
            elif achado := RE_PROTOCOLO.search(bloco):
                campos["protocolo"] = achado.group()

        layout = "xml_v1" if v1 else "xml_v2"
        registros.append(Registro(nome, local, "xml", layout, campos))

    malformado = False
    try:
        raiz = etree.fromstring(dados).tag
    except etree.XMLSyntaxError:
        malformado = True
        achado = re.search(r"<(comprovantes|Lote|lote)\b", texto)
        raiz = achado.group(1) if achado else "?"
        coletor.add(
            "xml_arquivo_mal_formado", nome, "arquivo", "não abre em um parser XML"
        )

    info = {
        "arquivo": nome,
        "formato": "xml",
        "codificacao": codificacao,
        "fim_de_linha": fim_de_linha(dados),
        "layouts": dict(Counter(r.layout for r in registros)),
        "raiz": raiz,
        "mal_formado": malformado,
        "registros": len(registros),
        "linhas_fora_do_layout": fora,
    }
    return info, registros


def _resumo_defeito_xml(bloco: str, defeito: str) -> str:
    if defeito == "xml_e_comercial_sem_escape":
        return "nome do favorecido com '&' literal (deveria ser '&amp;')"
    achado = RE_TAG_ABERTA.search(bloco)
    if achado:
        seguinte = re.match(r"/?\w+", bloco[achado.end() :])
        proxima = seguinte.group() if seguinte else "?"
        return f"<{achado.group(1)}> aberto e não fechado antes de <{proxima}>"
    return "tag sem fechamento"


def _valido(campo: str, valor: str) -> bool:
    return VALIDADORES[campo].fullmatch(valor) is not None


def _todos_validos(partes: list[str], ordem: tuple[str, ...]) -> bool:
    return len(partes) == len(ordem) and all(map(_valido, ordem, partes))


def _ano_plausivel(campo: str, valor: str) -> bool:
    """Desfaz o corte ambíguo de data colada: '02/04/261234,56' não é ano 2612."""
    if campo != "data":
        return True
    if curto := re.fullmatch(r"\d{2}/\d{2}/(\d{2})", valor):
        return curto.group(1) in ("25", "26", "27")
    return re.search(r"(?<!\d)20\d{2}(?!\d)", valor) is not None


def separar_colados(partes: list[str], ordem: tuple[str, ...]) -> list[list[str]]:
    """Cortes válidos quando falta um delimitador (dois campos vizinhos grudados)."""
    candidatos: list[list[str]] = []
    for i, junto in enumerate(partes[: len(ordem) - 1]):
        for corte in range(1, len(junto)):
            a, b = junto[:corte], junto[corte:]
            novo = [*partes[:i], a, b, *partes[i + 1 :]]
            if (
                _todos_validos(novo, ordem)
                and _ano_plausivel(ordem[i], a)
                and _ano_plausivel(ordem[i + 1], b)
                and novo not in candidatos
            ):
                candidatos.append(novo)
    return candidatos


def remover_delimitador_extra(
    partes: list[str], ordem: tuple[str, ...]
) -> list[list[str]]:
    candidatos: list[list[str]] = []
    for i, parte in enumerate(partes):
        novo = [*partes[:i], *partes[i + 1 :]]
        if parte == "" and _todos_validos(novo, ordem) and novo not in candidatos:
            candidatos.append(novo)
    return candidatos


def _campos_delimitados(
    linha: str,
    separador: str,
    ordem: tuple[str, ...],
    nome: str,
    local: str,
    coletor: Coletor,
) -> tuple[dict[str, object], bool]:
    """Devolve (campos, fora_do_layout). Tenta recuperar delimitador faltante ou sobrando."""
    partes = linha.split(separador)
    if len(partes) == len(ordem):
        return dict(zip(ordem, partes)), False

    falta = len(partes) < len(ordem)
    codigo = "txt_delimitador_faltando" if falta else "txt_delimitador_sobrando"
    recuperar = separar_colados if falta else remover_delimitador_extra
    candidatos = recuperar(partes, ordem) if abs(len(partes) - len(ordem)) == 1 else []
    coletor.add(
        codigo, nome, local, f"{len(partes)} campos em vez de {len(ordem)}: {linha}"
    )
    if len(candidatos) != 1:
        coletor.add("txt_linha_irrecuperavel", nome, local, linha)
        achado = RE_PROTOCOLO.search(linha)
        campos: dict[str, object] = dict.fromkeys(CAMPOS)
        campos["protocolo"] = achado.group() if achado else None
        return campos, True
    return dict(zip(ordem, candidatos[0])), True


def _campos_largura_fixa(
    linha: str, nome: str, local: str, coletor: Coletor
) -> tuple[dict[str, object], bool]:
    fora = len(linha) != LARGURA_FIXA
    if fora:
        coletor.add(
            "txt_largura_diferente_de_103",
            nome,
            local,
            f"{len(linha)} caracteres em vez de {LARGURA_FIXA}",
        )
    campos: dict[str, object] = {
        c: linha[f].strip() for c, f in FATIAS_LARGURA_FIXA.items()
    }
    campos["conta_destino"] = None
    return campos, fora


def identificar_layout_txt(linhas: list[str]) -> str:
    uteis = [x for x in linhas if x.strip() and not RE_RODAPE_TXT.fullmatch(x.rstrip())]
    uteis = uteis[:50]
    if uteis and uteis[0].startswith("protocolo;"):
        return "txt_ponto_virgula"
    if sum(x.count("|") >= 8 for x in uteis) > len(uteis) / 2:
        return "txt_pipe"
    if sum(bool(re.match(r"\d{8}[-\d]{13}", x)) for x in uteis) > len(uteis) / 2:
        return "txt_largura_fixa"
    return "desconhecido"


def ler_txt(caminho: Path, coletor: Coletor) -> tuple[dict, list[Registro]]:
    dados = caminho.read_bytes()
    texto, codificacao = decodificar(dados)
    nome = caminho.name
    linhas = [x.rstrip("\r") for x in texto.split("\n")]
    if linhas and linhas[-1] == "":
        linhas.pop()
    layout = identificar_layout_txt(linhas)
    registros: list[Registro] = []
    nao_registro: Counter = Counter()
    rodape: dict[str, object] | None = None
    fora = 0

    for numero, linha in enumerate(linhas, start=1):
        local = f"linha {numero}"
        if not linha.strip():
            nao_registro["em_branco"] += 1
            coletor.add("txt_linha_em_branco", nome, local, "(linha vazia)")
            continue
        if achado := RE_RODAPE_TXT.fullmatch(linha.rstrip()):
            quantidade, soma, quantidade_fixa = achado.groups()
            rodape = {"quantidade": int(quantidade or quantidade_fixa), "soma": soma}
            nao_registro["rodape_total"] += 1
            coletor.add("txt_rodape_total", nome, local, linha)
            continue
        if layout == "txt_ponto_virgula" and linha.startswith("protocolo;"):
            if numero == 1:
                nao_registro["cabecalho"] += 1
            else:
                nao_registro["cabecalho_repetido"] += 1
                coletor.add("txt_cabecalho_repetido", nome, local, linha)
            continue
        if layout == "txt_ponto_virgula":
            campos, ruim = _campos_delimitados(linha, ";", CAMPOS, nome, local, coletor)
        elif layout == "txt_pipe":
            campos, ruim = _campos_delimitados(
                linha, "|", ORDEM_PIPE, nome, local, coletor
            )
        elif layout == "txt_largura_fixa":
            campos, ruim = _campos_largura_fixa(linha, nome, local, coletor)
        else:
            coletor.add("txt_layout_desconhecido", nome, local, linha)
            nao_registro["layout_desconhecido"] += 1
            continue
        fora += ruim
        registros.append(Registro(nome, local, "txt", layout, campos))

    if codificacao not in ("ascii", "utf-8"):
        coletor.add("txt_nao_utf8", nome, "arquivo", f"codificação {codificacao}")
    info = {
        "arquivo": nome,
        "formato": "txt",
        "codificacao": codificacao,
        "fim_de_linha": fim_de_linha(dados),
        "layouts": {layout: len(registros)},
        "registros": len(registros),
        "linhas_fora_do_layout": fora,
        "linhas_nao_registro": dict(nao_registro),
        "rodape": rodape,
    }
    return info, registros


def _texto_celula(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def ler_excel(caminho: Path, coletor: Coletor) -> tuple[dict, list[Registro]]:
    nome = caminho.name
    livro = openpyxl.load_workbook(caminho, data_only=True)
    registros: list[Registro] = []
    abas: list[dict] = []

    for aba in livro.worksheets:
        linhas = list(aba.iter_rows(values_only=True))
        cabecalho = next(
            (
                i
                for i, linha in enumerate(linhas[:20])
                if any(_texto_celula(c).lower() in ("protocolo", "id") for c in linha)
            ),
            None,
        )
        info_aba: dict = {"aba": aba.title, "estado": aba.sheet_state}
        abas.append(info_aba)
        if cabecalho is None:
            info_aba.update(linha_cabecalho=None, registros=0, linhas=len(linhas))
            if aba.sheet_state == "hidden":
                coletor.add(
                    "excel_aba_oculta_auxiliar",
                    nome,
                    f"aba {aba.title}",
                    "sem registros",
                )
            else:
                coletor.add(
                    "excel_aba_sem_cabecalho", nome, f"aba {aba.title}", "sem cabeçalho"
                )
            continue

        titulos = [_texto_celula(c) for c in linhas[cabecalho]]
        nomes = [COLUNAS_EXCEL.get(t.lower()) for t in titulos]
        if faltando := [c for c in CAMPOS if c not in nomes]:
            coletor.add(
                "excel_coluna_nao_reconhecida",
                nome,
                f"aba {aba.title}",
                f"faltam {faltando}",
            )
        contagem: Counter = Counter()
        soma_rodape: str | None = None
        for numero, linha in enumerate(linhas[cabecalho + 1 :], start=cabecalho + 2):
            local = f"aba {aba.title}, linha {numero}"
            textos = [_texto_celula(c) for c in linha]
            if not any(textos):
                contagem["em_branco"] += 1
                coletor.add("excel_linha_em_branco", nome, local, "(linha vazia)")
                continue
            if "TOTAL" in (t.upper() for t in textos):
                contagem["rodape_total"] += 1
                somas = [c for c in linha if isinstance(c, int | float)]
                soma_rodape = f"{somas[0]:.2f}" if somas else None
                coletor.add(
                    "excel_rodape_total",
                    nome,
                    local,
                    "linha de soma 'TOTAL' após os dados",
                )
                continue
            campos = {c: v for c, v in zip(nomes, linha) if c}
            campos = {c: campos.get(c) for c in CAMPOS}
            contagem["registros"] += 1
            registros.append(Registro(nome, local, "xlsx", "excel", campos))

        if cabecalho:
            coletor.add(
                "excel_cabecalho_fora_da_linha_1",
                nome,
                f"aba {aba.title}",
                f"cabeçalho na linha {cabecalho + 1}",
            )
        info_aba.update(
            linha_cabecalho=cabecalho + 1,
            colunas=titulos,
            soma_rodape=soma_rodape,
            **contagem,
        )

    livro.close()
    info = {
        "arquivo": nome,
        "formato": "xlsx",
        "codificacao": "xlsx (XML interno)",
        "layouts": {"excel": len(registros)},
        "abas": abas,
        "registros": len(registros),
    }
    return info, registros


# ---------------------------------------------------------------- classificação de campos


def classificar_data(valor: object) -> tuple[str, date | None]:
    if valor is None or str(valor).strip() == "":
        return "vazia", None
    if isinstance(valor, datetime):
        return "excel_datetime", valor.date()
    if isinstance(valor, int | float):
        return "excel_numero_serial", date(1899, 12, 30) + timedelta(days=int(valor))
    texto = str(valor).strip()
    formatos = (
        ("AAAA-MM-DD", r"(\d{4})-(\d{2})-(\d{2})", "amd"),
        ("DD/MM/AAAA", r"(\d{2})/(\d{2})/(\d{4})", "dma"),
        ("DD/MM/AA", r"(\d{2})/(\d{2})/(\d{2})", "dma"),
        ("DD-mmm-AAAA", r"(\d{2})-([a-z]{3})-(\d{4})", "dma"),
        ("AAAAMMDD", r"(\d{4})(\d{2})(\d{2})", "amd"),
    )
    for rotulo, padrao, ordem in formatos:
        achado = re.fullmatch(padrao, texto)
        if not achado:
            continue
        a, mes, c = achado.groups()
        dia, ano = (a, c) if ordem == "dma" else (c, a)
        try:
            numero_mes = MESES[mes] if mes in MESES else int(mes)
            return rotulo, date(
                int(ano) + (2000 if len(ano) == 2 else 0), numero_mes, int(dia)
            )
        except (ValueError, KeyError):
            return "data_impossivel", None
    return "outro", None


def classificar_valor(valor: object, layout: str) -> tuple[str, Decimal | None]:
    if valor is None or str(valor).strip() == "":
        return "vazio", None
    if isinstance(valor, int | float):
        exato = Decimal(str(valor))
        rotulo = (
            "numero" if exato == exato.quantize(Decimal("0.01")) else "numero_3+_casas"
        )
        return rotulo, exato.quantize(Decimal("0.01"))
    texto = str(valor).strip()
    if layout == "txt_largura_fixa":
        if re.fullmatch(r"-?\d+", texto):
            return "centavos", Decimal(int(texto)) / 100
        return "outro", None
    prefixo = "R$ " if texto.startswith("R$") else ""
    numero = texto.removeprefix("R$").strip()
    formatos = (
        (
            "1.234,56",
            r"-?\d{1,3}(\.\d{3})+,\d{2}",
            lambda s: s.replace(".", "").replace(",", "."),
        ),
        ("1234,56", r"-?\d+,\d{1,2}", lambda s: s.replace(",", ".")),
        ("1234.56", r"-?\d+\.\d{1,2}", lambda s: s),
        ("1234", r"-?\d+", lambda s: s),
    )
    for rotulo, padrao, converter in formatos:
        if re.fullmatch(padrao, numero):
            return prefixo + rotulo, Decimal(converter(numero))
    return "outro", None


def forma_canonica(texto: str) -> str | None:
    minusculo = texto.lower()
    for chave, canonica in (("pix", "PIX"), ("ted", "TED"), ("bol", "BOL")):
        if chave in minusculo:
            return canonica
    return None


def normalizar_nome(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


# ---------------------------------------------------------------- cadastros e análise


@dataclass
class Cadastros:
    nome_por_cnpj: dict[str, str]
    centro_padrao_por_cnpj: dict[str, str]
    centros: set[str]


def ler_cadastros(base: Path) -> Cadastros:
    livro = openpyxl.load_workbook(base / "centros_de_custo.xlsx", data_only=True)
    centros = {
        str(linha[0])
        for linha in livro["centros_de_custo"].iter_rows(min_row=2, values_only=True)
        if linha[0]
    }
    nomes: dict[str, str] = {}
    padrao: dict[str, str] = {}
    for razao, cnpj, centro in livro["fornecedores"].iter_rows(
        min_row=2, values_only=True
    ):
        chave = re.sub(r"\D", "", str(cnpj))
        nomes[chave] = str(razao)
        padrao[chave] = str(centro)
    livro.close()
    return Cadastros(nomes, padrao, centros)


def _palavras_diferentes(registro: str, cadastro: str) -> str:
    a, b = set(registro.split()), set(cadastro.split())
    return f"no registro: {sorted(a - b)}; no cadastro: {sorted(b - a)}"


def nomes_de_referencia(
    registros: list[Registro], cadastros: Cadastros
) -> dict[str, str]:
    """Nome por CNPJ: o do cadastro; fora dele, o mais frequente nos próprios registros."""
    observados: defaultdict[str, Counter] = defaultdict(Counter)
    for reg in registros:
        _, cnpj = classificar_cnpj(_texto_celula(reg.campos["cnpj"]), reg.layout)
        nome = normalizar_nome(_texto_celula(reg.campos["favorecido"]))
        if len(cnpj) == 14 and cnpj not in cadastros.nome_por_cnpj and nome:
            observados[cnpj][nome] += 1
    referencia = {
        cnpj: contagem.most_common(1)[0][0] for cnpj, contagem in observados.items()
    }
    referencia.update(
        {c: normalizar_nome(n) for c, n in cadastros.nome_por_cnpj.items()}
    )
    return referencia


def _analisar_favorecido(
    reg: Registro,
    cnpj: str,
    referencia: dict[str, str],
    conhecidos: set[str],
    coletor: Coletor,
) -> None:
    nome = _texto_celula(reg.campos["favorecido"])
    largura_fixa = reg.layout == "txt_largura_fixa"

    def add(codigo: str, trecho: str) -> None:
        coletor.add(codigo, reg.arquivo, reg.local, trecho)

    if not nome:
        add("favorecido_vazio", "favorecido ausente")
        return
    if nome.isupper() and not largura_fixa:
        add(
            "favorecido_em_caixa_alta",
            "nome todo em maiúsculas fora do TXT de largura fixa",
        )
    normal = normalizar_nome(nome)
    esperado = referencia.get(cnpj)
    if esperado is None:
        if normal not in conhecidos:
            melhor = process.extractOne(normal, conhecidos, scorer=fuzz.ratio)
            parecido = melhor is not None and melhor[1] >= LIMIAR_GRAFIA
            sufixo = "parecido" if parecido else "desconhecido"
            add(f"favorecido_sem_cnpj_e_nome_{sufixo}", "CNPJ ausente ou incompleto")
        return
    if largura_fixa:
        if normal == esperado[:40].strip():
            if len(esperado) > 40:
                add(
                    "favorecido_cortado_em_40",
                    "nome maior que 40 caracteres, cortado no TXT",
                )
            return
    elif normal == esperado:
        return
    if esperado.startswith(f"{normal} "):
        add("favorecido_sem_sufixo_societario", _palavras_diferentes(normal, esperado))
    elif fuzz.ratio(normal, esperado) >= LIMIAR_GRAFIA:
        add("favorecido_grafia_diferente", _palavras_diferentes(normal, esperado))
    else:
        add("favorecido_outro_nome", _palavras_diferentes(normal, esperado))


def centro_normalizado(texto: str) -> str:
    """'ccrh01', 'cc-rh-01', 'CC RH 01' e 'RH-01' viram 'CC-RH-01'."""
    compacto = texto.upper().replace(" ", "")
    return re.sub(r"^(?:CC-?)?([A-Z]+)-?(\d+)$", r"CC-\1-\2", compacto)


def classificar_cnpj(texto: str, layout: str) -> tuple[str | None, str]:
    """Devolve (defeito ou None, só os dígitos depois de corrigir espaço e letra O)."""
    digitos = re.sub(r"\D", "", texto.replace("O", "0"))
    esperado = r"\d{14}" if layout == "txt_largura_fixa" else RE_CNPJ
    if not texto:
        return "cnpj_vazio", ""
    if re.fullmatch(esperado, texto):
        return None, digitos
    if "O" in texto:
        return "cnpj_com_letra_o", digitos
    if " " in texto:
        return "cnpj_com_espaco", digitos
    if len(digitos) < 14:
        return "cnpj_incompleto", digitos
    return "cnpj_formato_diferente", digitos


def parecidos_no_cadastro(
    cnpjs_fora: set[str], referencia: dict[str, str], cadastros: Cadastros
) -> list[dict]:
    """Para cada fornecedor fora do cadastro, a empresa cadastrada de nome mais parecido."""
    cadastrados = [normalizar_nome(n) for n in cadastros.nome_por_cnpj.values()]
    saida = []
    for cnpj in cnpjs_fora:
        if nome := referencia.get(cnpj):
            parecido, nota, _ = process.extractOne(nome, cadastrados, scorer=fuzz.ratio)
            saida.append(
                {"nome": nome, "mais_parecido": parecido, "semelhanca": round(nota)}
            )
    return sorted(saida, key=lambda x: (-x["semelhanca"], x["nome"]))


def analisar(registros: list[Registro], cadastros: Cadastros, coletor: Coletor) -> dict:
    """Conta anomalias de campo e devolve distribuições e a versão normalizada de cada registro."""
    dist: defaultdict[str, Counter] = defaultdict(Counter)
    normalizados: list[dict] = []
    referencia = nomes_de_referencia(registros, cadastros)
    conhecidos = set(referencia.values())
    cnpjs_fora: set[str] = set()
    valores: list[Decimal] = []
    datas: list[date] = []

    for reg in registros:
        c = reg.campos

        def add(codigo: str, trecho: str, reg: Registro = reg) -> None:
            coletor.add(codigo, reg.arquivo, reg.local, trecho)

        protocolo = _texto_celula(c["protocolo"])
        if reg.layout == "txt_largura_fixa" and re.fullmatch(r"PAG\d{10}", protocolo):
            protocolo = f"PAG-{protocolo[3:7]}-{protocolo[7:]}"
        if not protocolo:
            add("protocolo_vazio", "protocolo ausente")
        elif not RE_PROTOCOLO.fullmatch(protocolo):
            add("protocolo_fora_do_padrao", f"protocolo={protocolo!r}")

        formato_data, data_lida = classificar_data(c["data"])
        dist["formato_data"][formato_data] += 1
        if formato_data == "vazia":
            add("data_vazia", "data ausente")
        elif data_lida is None:
            add("data_invalida", f"data={_texto_celula(c['data'])!r}")
        else:
            datas.append(data_lida)
            dist["ano"][str(data_lida.year)] += 1
            if data_lida > DATA_DE_REFERENCIA:
                add("data_no_futuro", f"data lida como {data_lida.isoformat()}")
            elif data_lida.year != 2026:
                add("data_fora_de_2026", f"data lida como {data_lida.isoformat()}")

        formato_valor, valor = classificar_valor(c["valor"], reg.layout)
        dist["formato_valor"][formato_valor] += 1
        if formato_valor == "vazio":
            add("valor_vazio", "valor ausente")
        elif valor is None:
            add("valor_ilegivel", f"valor={_texto_celula(c['valor'])!r}")
        else:
            valores.append(valor)
            if valor < 0:
                add("valor_negativo", f"valor={_texto_celula(c['valor'])!r}")
            elif valor == 0:
                add("valor_zero", f"valor={_texto_celula(c['valor'])!r}")
            elif valor >= VALOR_MUITO_ALTO:
                add("valor_muito_alto", f"valor={_texto_celula(c['valor'])!r}")

        cnpj_bruto = _texto_celula(c["cnpj"])
        defeito, cnpj = classificar_cnpj(cnpj_bruto, reg.layout)
        if defeito:
            add(defeito, re.sub(r"\d", "9", cnpj_bruto) or "CNPJ ausente")
        if len(cnpj) == 14 and cnpj not in cadastros.nome_por_cnpj:
            add("cnpj_fora_do_cadastro", "CNPJ não existe na aba fornecedores")
            cnpjs_fora.add(cnpj)
        _analisar_favorecido(reg, cnpj, referencia, conhecidos, coletor)

        centro_bruto = _texto_celula(c["centro_custo"])
        centro = centro_normalizado(centro_bruto)
        if not centro:
            add("centro_custo_vazio", "centro de custo ausente")
        elif centro not in cadastros.centros:
            add("centro_custo_inexistente", f"centro_custo={centro_bruto!r}")
        elif centro != centro_bruto:
            add(
                "centro_custo_grafia_variante",
                f"centro_custo={centro_bruto!r} (={centro})",
            )
        if centro in cadastros.centros and cnpj in cadastros.centro_padrao_por_cnpj:
            igual = centro == cadastros.centro_padrao_por_cnpj[cnpj]
            dist["centro_vs_padrao_do_fornecedor"][
                "igual" if igual else "diferente"
            ] += 1

        forma_bruta = _texto_celula(c["forma"])
        forma = forma_canonica(forma_bruta)
        dist["forma"][forma_bruta or "(vazia)"] += 1
        if not forma_bruta:
            add("forma_vazia", "forma de pagamento ausente")
        elif forma is None:
            add("forma_desconhecida", f"forma={forma_bruta!r}")
        elif forma_bruta != forma:
            add("forma_com_grafia_variada", f"forma={forma_bruta!r} (={forma})")

        conta = _texto_celula(c["conta_destino"])
        if reg.layout != "txt_largura_fixa":
            barras = conta.startswith("BOL:")
            if not conta:
                add("conta_vazia", "conta de destino ausente")
            elif barras:
                dist["digitos_codigo_de_barras"][str(len(conta) - 4)] += 1
            elif not re.fullmatch(r"\d{3}/\d{4}/\d{5}-\d", conta):
                add("conta_formato_diferente", re.sub(r"\d", "9", conta)[:30])
            if conta and forma and barras != (forma == "BOL"):
                tipo = "código de barras" if barras else "conta"
                add("forma_incompativel_com_conta", f"forma={forma}, destino é {tipo}")

        via = _texto_celula(c["via"])
        dist["via"][via or "(vazia)"] += 1
        numero_via = re.sub(r"\D", "", via)
        if not via:
            add("via_vazia", "via ausente")
        elif numero_via not in ("1", "2"):
            add("via_desconhecida", f"via={via!r}")

        normalizados.append(
            {
                "reg": reg,
                "protocolo": protocolo if RE_PROTOCOLO.fullmatch(protocolo) else "",
                "data": data_lida,
                "valor": valor,
                "cnpj": cnpj if len(cnpj) == 14 else "",
                "centro_custo": centro,
                "forma": forma,
                "conta_destino": ""
                if conta.startswith("BOL:")
                else re.sub(r"\D", "", conta),
                "codigo_de_barras": conta[4:] if conta.startswith("BOL:") else "",
                "via": numero_via,
            }
        )

    quantis = statistics.quantiles(valores, n=100)
    return {
        "distribuicoes": {k: dict(v.most_common()) for k, v in dist.items()},
        "valores": {
            "minimo": str(min(valores)),
            "p1": str(quantis[0]),
            "mediana": str(quantis[49]),
            "p99": str(quantis[98]),
            "maximo": str(max(valores)),
        },
        "datas": {"minima": min(datas).isoformat(), "maxima": max(datas).isoformat()},
        "cnpjs_distintos_fora_do_cadastro": len(cnpjs_fora),
        "fornecedores_fora_do_cadastro": parecidos_no_cadastro(
            cnpjs_fora, referencia, cadastros
        ),
        "normalizados": normalizados,
    }


def analisar_protocolos(normalizados: list[dict], coletor: Coletor) -> dict:
    """Agrupa por protocolo para separar cópia, 2ª via e conflito de dados."""
    grupos: defaultdict[str, list[dict]] = defaultdict(list)
    sem_protocolo: list[dict] = []
    for item in normalizados:
        (grupos[item["protocolo"]] if item["protocolo"] else sem_protocolo).append(item)

    tipos: Counter = Counter()
    onde: Counter = Counter()
    comparados = ("data", "valor", "cnpj", "centro_custo", "forma", "conta_destino")
    for protocolo, itens in grupos.items():
        if len(itens) == 1:
            if itens[0]["via"] == "2":
                tipos["so_existe_a_2a_via"] += 1
            continue
        divergentes = [
            campo
            for campo in comparados
            if len({i[campo] for i in itens if i[campo] not in (None, "")}) > 1
        ]
        vias = {i["via"] for i in itens}
        arquivos = {i["reg"].arquivo for i in itens}
        onde["em_arquivos_diferentes" if len(arquivos) > 1 else "no_mesmo_arquivo"] += 1
        if divergentes:
            tipo = "conflito_em_" + "+".join(divergentes)
            codigo = "protocolo_repetido_com_dados_diferentes"
        else:
            tipo = "2a_via_com_mesmos_dados" if len(vias) > 1 else "copia_identica"
            codigo = f"protocolo_repetido_{tipo}"
        tipos[tipo] += 1
        if len({i["codigo_de_barras"] for i in itens if i["codigo_de_barras"]}) > 1:
            coletor.add(
                "protocolo_repetido_codigo_de_barras_diferente",
                itens[0]["reg"].arquivo,
                itens[0]["reg"].local,
                f"{protocolo}: registros do mesmo pagamento com códigos diferentes",
            )
        primeiro, segundo = itens[0]["reg"], itens[1]["reg"]
        coletor.add(
            codigo,
            primeiro.arquivo,
            primeiro.local,
            f"{protocolo} também em {segundo.arquivo} ({segundo.local}); {tipo}",
        )

    def chave(item: dict) -> tuple:
        return item["data"], item["valor"], item["cnpj"]

    por_chave: defaultdict[tuple, set[str]] = defaultdict(set)
    for protocolo, itens in grupos.items():
        for item in itens:
            if all(chave(item)):
                por_chave[chave(item)].add(protocolo)
    recuperaveis: Counter = Counter()
    for item in sem_protocolo:
        achados = por_chave.get(chave(item), set()) if all(chave(item)) else set()
        rotulo = {0: "nenhum", 1: "um"}.get(len(achados), "varios")
        recuperaveis[f"protocolos_com_mesma_data_valor_cnpj_{rotulo}"] += 1

    return {
        "protocolos_distintos": len(grupos),
        "registros_sem_protocolo": len(sem_protocolo),
        "protocolos_com_mais_de_um_registro": sum(len(g) > 1 for g in grupos.values()),
        "tipos_de_repeticao": dict(tipos.most_common()),
        "onde_se_repetem": dict(onde),
        "sem_protocolo_por_data_valor_cnpj": dict(recuperaveis),
        "mesma_data_valor_cnpj_em_protocolos_diferentes": sum(
            len(p) > 1 for p in por_chave.values()
        ),
    }


# ---------------------------------------------------------------- execução


def conferir_rodapes(arquivos: list[dict], normalizados: list[dict]) -> dict:
    """Compara quantidade e soma declaradas nos rodapés 'TOTAL' com o que foi lido."""
    somas: defaultdict[tuple[str, str], Decimal] = defaultdict(Decimal)
    quantidades: Counter = Counter()
    for item in normalizados:
        reg = item["reg"]
        aba = (
            reg.local.split(",")[0].removeprefix("aba ")
            if reg.formato == "xlsx"
            else ""
        )
        quantidades[(reg.arquivo, aba)] += 1
        somas[(reg.arquivo, aba)] += item["valor"] or Decimal(0)

    declarados = []
    for info in arquivos:
        if rodape := info.get("rodape"):
            declarados.append(
                (info["arquivo"], "", rodape["quantidade"], rodape["soma"])
            )
        for aba in info.get("abas", []):
            if soma := aba.get("soma_rodape"):
                declarados.append((info["arquivo"], aba["aba"], None, soma))

    resultado: Counter = Counter()
    divergencias = []
    for arquivo, aba, quantidade, soma in declarados:
        chave = (arquivo, aba)
        if quantidade is not None:
            resultado[
                "quantidade_confere" if quantidade == quantidades[chave] else "nao"
            ] += 1
        if soma is not None:
            diferenca = somas[chave] - Decimal(soma)
            resultado[
                "soma_confere" if abs(diferenca) < Decimal("0.01") else "soma_diverge"
            ] += 1
            if abs(diferenca) >= Decimal("0.01"):
                divergencias.append(
                    {"arquivo": arquivo, "aba": aba, "diferenca": str(diferenca)}
                )
    return {**resultado, "rodapes": len(declarados), "somas_divergentes": divergencias}


def perfilar(base: Path) -> dict:
    coletor = Coletor()
    arquivos: list[dict] = []
    registros: list[Registro] = []
    leitores = (
        ("xml", "*.xml", ler_xml),
        ("txt", "*.txt", ler_txt),
        ("excel", "*.xlsx", ler_excel),
    )
    for pasta, padrao, leitor in leitores:
        for caminho in sorted((base / "comprovantes" / pasta).glob(padrao)):
            info, lidos = leitor(caminho, coletor)
            arquivos.append(info)
            registros.extend(lidos)

    analise = analisar(registros, ler_cadastros(base), coletor)
    normalizados = analise.pop("normalizados")
    protocolos = analisar_protocolos(normalizados, coletor)
    return {
        "total_registros": len(registros),
        "total_esperado": TOTAL_ESPERADO,
        "diferenca": len(registros) - TOTAL_ESPERADO,
        "arquivos_por_formato": dict(Counter(a["formato"] for a in arquivos)),
        "registros_por_formato": dict(Counter(r.formato for r in registros)),
        "registros_por_layout": dict(Counter(r.layout for r in registros)),
        **analise,
        "protocolos": protocolos,
        "conferencia_rodapes": conferir_rodapes(arquivos, normalizados),
        "anomalias": coletor.exportar(),
        "arquivos": arquivos,
    }


def imprimir_resumo(perfil: dict) -> None:
    for chave in (
        "total_registros",
        "diferenca",
        "arquivos_por_formato",
        "registros_por_formato",
        "registros_por_layout",
        "valores",
        "datas",
        "distribuicoes",
        "cnpjs_distintos_fora_do_cadastro",
        "protocolos",
        "conferencia_rodapes",
    ):
        print(f"{chave}: {perfil[chave]}")
    print("\nanomalias (casos / arquivos):")
    for codigo, item in perfil["anomalias"].items():
        print(f"  {codigo}: {item['casos']} / {item['n_arquivos']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument(
        "--saida", type=Path, default=Path("data/processed/perfil.json")
    )
    args = parser.parse_args()

    perfil = perfilar(args.base)
    texto = json.dumps(perfil, ensure_ascii=False, indent=2)
    verificar_sem_vazamento(texto)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(texto, encoding="utf-8")
    imprimir_resumo(perfil)


if __name__ == "__main__":
    main()
