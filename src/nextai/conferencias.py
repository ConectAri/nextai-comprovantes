"""Conferências das decisões que não usam o gabarito.

Os critérios são reescritos aqui, a partir da política, sem reaproveitar as funções
que dão a permissão e redigem a resposta: senão repetiriam o mesmo erro.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import replace
from datetime import datetime
from decimal import Decimal

from nextai.cadastros import Cadastros, Solicitante
from nextai.decisao import ACAO, ID, JUSTIFICATIVA, RESPOSTA, decidir_todos
from nextai.politica import ENVIAR, ESCALAR, PEDIR

RE_DATA = r"\d{2}/\d{2}/\d{4}"
RE_VALOR = r"R\$ [\d.]+,\d{2}"
CHAMADA_DA_PERGUNTA = "Pode me informar "


# ------------------------------------------------------------------ permissão


def autorizado(area: str, centro: str | None, dona: str | None) -> bool:
    """Folha: só RH e Finanças. Fora dela: só a área dona, e Finanças nunca."""
    if centro == "CC-RH-02":
        return area in ("RH", "Finanças")
    return area != "Finanças" and dona is not None and area == dona


def _centro(registro: dict, cadastros: Cadastros) -> str | None:
    if registro["centro_custo"] in cadastros.centros:
        return registro["centro_custo"]
    return cadastros.centro_padrao_por_cnpj.get(registro["cnpj"])


def estresse_de_permissao(
    pedidos: Iterable[dict],
    busca: Iterable[dict],
    comprovantes: Iterable[dict],
    cadastros: Cadastros,
    solicitantes: Sequence[Solicitante],
) -> dict[str, int]:
    """Refaz cada pedido de pagamento único como se viesse de cada área.

    Nada é gravado: só os contadores ficam.
    """
    unicos = {a["id_pedido"]: a for a in busca if a["status_busca"] == "unico"}
    dos_unicos = [p for p in pedidos if p["id_pedido"] in unicos]
    usados = {a["protocolo"] for a in unicos.values()}
    relevantes = [c for c in comprovantes if c["protocolo"] in usados]
    registros = {
        (c["protocolo"], c["arquivo"], c["aba"], c["linha"]): c for c in relevantes
    }
    centros = {
        i: _centro(
            registros[a["protocolo"], a["arquivo"], a["aba"], a["linha"]], cadastros
        )
        for i, a in unicos.items()
    }
    donas = {codigo: c.area_dona for codigo, c in cadastros.centros.items()}
    areas = sorted({s.area for s in solicitantes} | set(donas.values()) - {""})

    contagem: Counter[str] = Counter()
    for area in areas:
        trocados = [replace(s, area=area) for s in solicitantes]
        for linha in decidir_todos(
            dos_unicos, unicos.values(), relevantes, cadastros, trocados
        ):
            centro = centros[linha[ID]]
            pode = autorizado(area, centro, donas.get(centro))
            envia = linha[ACAO] == ENVIAR
            contagem["combinacoes"] += 1
            contagem["envios"] += envia
            contagem["envios_esperados"] += pode
            contagem["violacoes"] += envia and not pode
    return {
        "pedidos": len(dos_unicos),
        "areas": len(areas),
        **{
            c: contagem[c]
            for c in ("combinacoes", "envios", "envios_esperados", "violacoes")
        },
    }


# ------------------------------------------------------------------ respostas


def _cadastrados_no_protocolo(registros: Sequence[dict], campo: str) -> set:
    """O que as cópias informam; data no futuro não conta (D-023)."""
    return {
        r[campo]
        for r in registros
        if r[campo] is not None
        and not (campo == "data" and "data_no_futuro" in (r["defeitos"] or ()))
    }


def _problemas_de_envio(
    resposta: str, fornecedor: str | None, registros: Sequence[dict]
) -> list[str]:
    problemas = []
    if not fornecedor or fornecedor not in resposta:
        problemas.append("envio sem o fornecedor")
    datas = {
        datetime.strptime(d, "%d/%m/%Y").date() for d in re.findall(RE_DATA, resposta)
    }
    if len(datas) != 1 or datas != _cadastrados_no_protocolo(registros, "data"):
        problemas.append("envio com data ausente ou diferente do pagamento")
    valores = {
        Decimal(v.removeprefix("R$ ").replace(".", "").replace(",", "."))
        for v in re.findall(RE_VALOR, resposta)
    }
    if len(valores) != 1 or valores != _cadastrados_no_protocolo(registros, "valor"):
        problemas.append("envio com valor ausente ou diferente do pagamento")
    return problemas


def _problemas_de_pergunta(resposta: str, pedido: dict) -> list[str]:
    problemas = []
    pedida = next(
        (
            linha.removeprefix(CHAMADA_DA_PERGUNTA)
            for linha in resposta.splitlines()
            if linha.startswith(CHAMADA_DA_PERGUNTA)
        ),
        "",
    )
    if not any(x in pedida for x in ("data", "valor", "razão social", "CNPJ")):
        problemas.append("pergunta que não diz o que falta")
    if re.search(rf"{RE_DATA}|R\$|PAG-", resposta):
        problemas.append("pergunta que cita pagamento")
    for palavra, campo in (("data", "data_mencionada"), ("valor", "valor_mencionado")):
        inicio, fim = pedido[f"{campo}_min"], pedido[f"{campo}_max"]
        if palavra in pedida and inicio is not None and inicio == fim:
            problemas.append("pergunta por algo que o pedido já trazia")
    return problemas


def _problemas_de_escalada(resposta: str, nomes: Iterable[str]) -> list[str]:
    problemas = []
    if "financeiro" not in resposta or "retornar" not in resposta:
        problemas.append("escalada sem dizer que o financeiro vai retornar")
    revela = re.search(rf"{RE_DATA}|R\$|PAG-", resposta)
    if revela or any(n and n in resposta for n in nomes):
        problemas.append("escalada que cita fornecedor ou pagamento")
    return problemas


PROBLEMAS = (
    "mais de 5 linhas",
    "dígito fora da data e do valor",
    "20 ou mais dígitos seguidos",
    "sequência longa de dígitos na justificativa",
    "envio sem o fornecedor",
    "envio com data ausente ou diferente do pagamento",
    "envio com valor ausente ou diferente do pagamento",
    "pergunta que não diz o que falta",
    "pergunta que cita pagamento",
    "pergunta por algo que o pedido já trazia",
    "escalada sem dizer que o financeiro vai retornar",
    "escalada que cita fornecedor ou pagamento",
)


def conferir_respostas(
    decisoes: Sequence[dict],
    pedidos: Iterable[dict],
    busca: Iterable[dict],
    comprovantes: Iterable[dict],
    cadastros: Cadastros,
) -> dict[str, object]:
    """Contagem de respostas por ação e de cada problema encontrado."""
    pedido_de = {p["id_pedido"]: p for p in pedidos}
    achado_de = {a["id_pedido"]: a for a in busca}
    por_protocolo: dict[str, list[dict]] = {}
    for registro in comprovantes:
        por_protocolo.setdefault(registro["protocolo"], []).append(registro)

    encontrados: Counter[str] = Counter()
    for linha in decisoes:
        resposta, pedido = linha[RESPOSTA], pedido_de[linha[ID]]
        achado = achado_de[linha[ID]]
        fornecedor = cadastros.nome_por_cnpj.get(achado["fornecedor_cnpj"])
        sem_data_e_valor = re.sub(rf"{RE_DATA}|{RE_VALOR}", "", resposta)
        problemas = []
        if len(resposta.splitlines()) > 5:
            problemas.append("mais de 5 linhas")
        if re.search(r"\d", sem_data_e_valor):
            problemas.append("dígito fora da data e do valor")
        if re.search(r"\d{20,}", resposta):
            problemas.append("20 ou mais dígitos seguidos")
        if re.search(r"(?:\d[\s./_-]*){5,}", linha[JUSTIFICATIVA]):
            problemas.append("sequência longa de dígitos na justificativa")
        if linha[ACAO] == ENVIAR:
            registros = por_protocolo.get(achado["protocolo"], [])
            problemas += _problemas_de_envio(resposta, fornecedor, registros)
        elif linha[ACAO] == PEDIR:
            problemas += _problemas_de_pergunta(resposta, pedido)
        elif linha[ACAO] == ESCALAR:
            nomes = fornecedor, pedido.get("fornecedor_mencionado_original")
            problemas += _problemas_de_escalada(resposta, nomes)
        encontrados.update(problemas)
    return {
        "por_acao": dict(Counter(x[ACAO] for x in decisoes).most_common()),
        "problemas": {p: encontrados[p] for p in PROBLEMAS},
    }


def mascarar_resposta(resposta: str, fornecedor: str | None) -> str:
    if fornecedor:
        resposta = resposta.replace(fornecedor, "<FORNECEDOR>")
    return re.sub(r"\d", "#", resposta)


def exemplos_mascarados(
    decisoes: Sequence[dict], busca: Iterable[dict], cadastros: Cadastros
) -> list[tuple[str, str]]:
    """Um exemplo de cada texto distinto: (ação, resposta mascarada)."""
    cnpj_de = {a["id_pedido"]: a["fornecedor_cnpj"] for a in busca}
    exemplos: dict[tuple[str, str], str] = {}
    for linha in sorted(decisoes, key=lambda x: x[ID]):
        nome = cadastros.nome_por_cnpj.get(cnpj_de[linha[ID]])
        texto = mascarar_resposta(linha[RESPOSTA], nome)
        # Um envio de folha e um de fornecedor bastam como exemplos de envio.
        forma = str("Folha" in linha[RESPOSTA]) if linha[ACAO] == ENVIAR else texto
        exemplos.setdefault((linha[ACAO], forma), texto)
    return [(acao, texto) for (acao, _), texto in sorted(exemplos.items())]
