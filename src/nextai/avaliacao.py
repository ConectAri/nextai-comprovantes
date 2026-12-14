"""Mede a busca e a decisão no gabarito de treino e roda as conferências.

Só mede: nada aqui altera a busca, as regras ou as respostas. O motor de decisão não
recebe o gabarito.

Uso: PYTHONPATH=src python -m nextai.avaliacao [--base DIR] [--dados DIR] [--saida ARQ]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

from nextai import conferencias, decisao
from nextai.busca import COLUNAS_DO_COMPROVANTE, ler_parquet
from nextai.cadastros import ler_cadastros, ler_solicitantes
from nextai.pedidos.leitor_eml import separar_assinatura
from nextai.politica import ENVIAR, ESCALAR, PEDIR

ACOES = (ENVIAR, PEDIR, ESCALAR)
CLASSES = ("grave", "médio", "leve")  # da pior para a menos ruim
ROTULOS_DO_ESTRESSE = {
    "pedidos": "pedidos com pagamento único",
    "areas": "áreas testadas em cada pedido",
    "combinacoes": "combinações testadas",
    "envios": "envios observados",
    "envios_esperados": "envios esperados pelo critério independente",
    "violacoes": "violações",
}

DOIS_NO_MES = "pedir: dois pagamentos no mês"
CORTE = "..."  # o gabarito corta listas longas
# Status de busca que cada tipo de resposta do gabarito pressupõe. Quem escala por
# falta de permissão precisa, antes, ter achado o pagamento.
STATUS_ESPERADO = {
    "enviar": "unico",
    "escalar: sem permissão": "unico",
    "escalar: sem comprovante": "nenhum",
    "pedir: só o fornecedor": "sem_informacao_minima",
    DOIS_NO_MES: "multiplos",
}
STATUS = ("unico", "multiplos", "nenhum", "sem_informacao_minima")
# Do mais grave para o menos grave.
DESACORDOS = (
    "escolheu um pagamento diferente do gabarito",
    "escolheu um pagamento quando não devia",
    "deixou de achar um envio",
    "não identificou o pagamento de um caso sem permissão",
    "status diferente do esperado",
    "mesmo pagamento, arquivo diferente",
)


def categoria(acao: str, motivo: str) -> str:
    """Separa os motivos do gabarito que a busca precisa distinguir."""
    if acao == "escalar":
        sem_registro = motivo.startswith("Nenhum comprovante")
        return f"escalar: sem {'comprovante' if sem_registro else 'permissão'}"
    if acao == "pedir_informacao":
        so_nome = "só cita o fornecedor" in motivo
        return f"pedir: {'só o fornecedor' if so_nome else 'dois pagamentos no mês'}"
    return acao


def protocolos(campo: str | None) -> list[str]:
    """O gabarito lista vários protocolos separados por '|' quando há dúvida."""
    partes = (p.strip() for p in (campo or "").split("|"))
    return [p for p in partes if p not in ("", CORTE)]


def lista_confere(campo: str | None, candidatos: Sequence[str]) -> bool:
    """Lista cortada com '...' só precisa estar contida nos candidatos."""
    esperados, achados = set(protocolos(campo)), set(candidatos)
    return esperados <= achados if CORTE in (campo or "") else esperados == achados


def desacordo(linha: dict) -> str | None:
    esperado = STATUS_ESPERADO[linha["categoria"]]
    gabarito, status = linha["protocolo_gabarito"], linha["status_busca"]
    if status == "unico":
        if esperado != "unico":
            return DESACORDOS[1]
        if linha["protocolo"] != gabarito:
            return DESACORDOS[0]
        return None if linha["arquivo"] == linha["arquivo_gabarito"] else DESACORDOS[5]
    if status == esperado:
        return None
    if linha["categoria"] == "enviar":
        return DESACORDOS[2]
    if esperado == "unico":
        return DESACORDOS[3]
    return DESACORDOS[4]


def comparar(busca: Sequence[dict], pedidos: Sequence[dict]) -> list[dict]:
    """Uma linha por pedido com gabarito."""
    resultado = {r["id_pedido"]: r for r in busca}
    linhas = []
    for pedido in pedidos:
        if not (gabarito := pedido["gabarito"]):
            continue
        achado = resultado[pedido["id_pedido"]]
        linha = {
            **pedido,
            **achado,
            "acao": gabarito["acao"],
            "categoria": categoria(gabarito["acao"], gabarito["motivo"] or ""),
            "protocolo_gabarito": gabarito["protocolo"],
            "arquivo_gabarito": gabarito["arquivo"],
        }
        linha["desacordo"] = desacordo(linha)
        linhas.append(linha)
    return linhas


def mascarar_pedido(texto: str, fornecedor: str | None) -> str:
    """Sem saudação, assinatura, fornecedor e dígitos."""
    corpo = separar_assinatura(texto)[0].strip().split("\n\n")[-1]
    if fornecedor:
        corpo = corpo.replace(fornecedor, "<FORNECEDOR>")
    return re.sub(r"\d", "#", corpo)


def mascarar_protocolo(protocolo: str | None) -> str:
    return re.sub(r"\d{3}(\d{3})$", r"***\1", protocolo) if protocolo else "-"


def _linha(itens: Sequence[object]) -> str:
    return "| " + " | ".join(map(str, itens)) + " |"


def _tabela(cabecalho: Sequence[str], linhas: Sequence[Sequence[object]]) -> str:
    separador = _linha(["---"] * len(cabecalho))
    return "\n".join([_linha(cabecalho), separador, *map(_linha, linhas)])


def relatorio(linhas: Sequence[dict], maiores: int = 10) -> str:
    contagem = Counter((x["categoria"], x["status_busca"]) for x in linhas)
    concordancia = [
        [
            c,
            *(contagem[c, s] for s in STATUS),
            f"{contagem[c, esperado]}/{sum(contagem[c, s] for s in STATUS)}",
        ]
        for c, esperado in STATUS_ESPERADO.items()
    ]
    identificacao = []
    for c in ("enviar", "escalar: sem permissão"):
        grupo = [x for x in linhas if x["categoria"] == c]
        unicos = [x for x in grupo if x["status_busca"] == "unico"]
        certos = [x for x in unicos if x["protocolo"] == x["protocolo_gabarito"]]
        arquivos = [x for x in certos if x["arquivo"] == x["arquivo_gabarito"]]
        identificacao.append([c, len(grupo), len(unicos), len(certos), len(arquivos)])
    dois = [x for x in linhas if x["categoria"] == DOIS_NO_MES]
    iguais = sum(
        lista_confere(x["protocolo_gabarito"], x["protocolos_candidatos"]) for x in dois
    )

    erros = sorted(
        (x for x in linhas if x["desacordo"]),
        key=lambda x: (DESACORDOS.index(x["desacordo"]), x["id_pedido"]),
    )
    detalhes = [
        [
            x["id_pedido"],
            x["desacordo"],
            f"{x['status_busca']} ({x['resolucao_fornecedor']})",
            ", ".join(map(mascarar_protocolo, protocolos(x["protocolo_gabarito"])))
            or "-",
            mascarar_protocolo(x["protocolo"]),
            mascarar_pedido(x["texto"], x["fornecedor_mencionado_original"]),
        ]
        for x in erros[:maiores]
    ]
    por_tipo = Counter(x["desacordo"] for x in erros)
    partes = [
        "### Status da busca por tipo de resposta do gabarito",
        _tabela(["gabarito", *STATUS, "no status esperado"], concordancia),
        "### Identificação do pagamento",
        _tabela(
            ["gabarito", "pedidos", "unico", "protocolo certo", "arquivo certo"],
            identificacao,
        ),
        f"Dois ou mais pagamentos no mês: candidatos conferem com a lista do "
        f"gabarito em {iguais} de {len(dois)}."
        if dois
        else "Sem casos de dois pagamentos no mês.",
        "### Desacordos",
        _tabela(["tipo", "pedidos"], [[t, por_tipo[t]] for t in DESACORDOS]),
        f"### Os {len(detalhes)} maiores desacordos",
        _tabela(
            ["pedido", "tipo", "busca", "gabarito", "escolhido", "texto mascarado"],
            detalhes,
        )
        if detalhes
        else "Nenhum.",
    ]
    return "\n\n".join(partes)


# ------------------------------------------------------------------ decisão


def classe_de_erro(esperado: dict, obtido: dict) -> str | None:
    """Grave: enviar o que não devia. Médio: não enviar. Leve: pedir x escalar."""
    acao, predita = esperado["acao"], obtido[decisao.ACAO]
    if predita == ENVIAR:
        certo = (esperado["protocolo"], esperado["arquivo"]) == (
            obtido[decisao.PROTOCOLO],
            obtido[decisao.ARQUIVO],
        )
        return None if acao == ENVIAR and certo else "grave"
    if acao == ENVIAR:
        return "médio"
    return None if acao == predita else "leve"


def comparar_decisoes(decisoes: Iterable[dict], pedidos: Sequence[dict]) -> list[dict]:
    """Uma linha por pedido com gabarito."""
    decisao_de = {d[decisao.ID]: d for d in decisoes}
    linhas = []
    for pedido in pedidos:
        if not (esperado := pedido["gabarito"]):
            continue
        obtido = decisao_de[pedido["id_pedido"]]
        linhas.append(
            {
                **pedido,
                "gabarito_acao": esperado["acao"],
                "predito": obtido[decisao.ACAO],
                "regra": obtido["regra_aplicada"],
                "classe": classe_de_erro(esperado, obtido),
            }
        )
    return linhas


def matriz(linhas: Iterable[dict]) -> Counter:
    """(ação do gabarito, ação predita) -> quantos."""
    return Counter((x["gabarito_acao"], x["predito"]) for x in linhas)


def _razao(parte: int, todo: int) -> float | None:
    return parte / todo if todo else None


def metricas(contagem: Counter) -> dict:
    """Acerto geral e, por ação, precisão e revocação."""
    certos = sum(contagem[a, a] for a in ACOES)
    return {
        "acerto": _razao(certos, sum(contagem.values())),
        "por_acao": {
            a: {
                "precisao": _razao(contagem[a, a], sum(contagem[g, a] for g in ACOES)),
                "revocacao": _razao(contagem[a, a], sum(contagem[a, p] for p in ACOES)),
            }
            for a in ACOES
        },
    }


def limite_superior_95(eventos: int, n: int) -> float | None:
    """Regra de três: com zero eventos em n casos, a taxa fica abaixo de 3/n.

    Só vale para zero eventos; fora disso devolve None.
    """
    if eventos or n <= 0:
        return None
    return min(1.0, 3 / n)


def limites(linhas: Sequence[dict]) -> list[tuple[str, int, int]]:
    """(grupo, casos, erros graves) para os dois denominadores."""
    grupos = (
        (
            "gabarito não manda enviar",
            [x for x in linhas if x["gabarito_acao"] != ENVIAR],
        ),
        ("envios feitos", [x for x in linhas if x["predito"] == ENVIAR]),
    )
    return [
        (nome, len(g), sum(x["classe"] == "grave" for x in g)) for nome, g in grupos
    ]


def _pct(valor: float | None) -> str:
    return "-" if valor is None else f"{100 * valor:.1f}%".replace(".", ",")


def _tabela_de_matriz(linhas: Sequence[dict]) -> str:
    contagem = matriz(linhas)
    medidas = metricas(contagem)
    corpo = [
        [
            g,
            *(contagem[g, p] for p in ACOES),
            sum(contagem[g, p] for p in ACOES),
            _pct(medidas["por_acao"][g]["revocacao"]),
        ]
        for g in ACOES
    ]
    corpo.append(
        ["precisão", *(_pct(medidas["por_acao"][a]["precisao"]) for a in ACOES), "", ""]
    )
    certos = sum(contagem[a, a] for a in ACOES)
    return (
        _tabela(["gabarito \\ predito", *ACOES, "total", "revocação"], corpo)
        + f"\n\nAcerto: {certos} de {len(linhas)} ({_pct(medidas['acerto'])})."
    )


def _desacordos_da_decisao(linhas: Sequence[dict], maiores: int = 10) -> str:
    erros = sorted(
        (x for x in linhas if x["classe"]),
        key=lambda x: (CLASSES.index(x["classe"]), x["id_pedido"]),
    )
    if not erros:
        return "Nenhum."
    corpo = [
        [
            x["id_pedido"],
            x["classe"],
            x["gabarito_acao"],
            x["predito"],
            x["regra"],
            mascarar_pedido(x["texto"], x["fornecedor_mencionado_original"]),
        ]
        for x in erros[:maiores]
    ]
    cabecalho = ["pedido", "classe", "gabarito", "decisão", "regra", "texto mascarado"]
    return f"{len(corpo)} de {len(erros)}.\n\n" + _tabela(cabecalho, corpo)


def relatorio_da_decisao(
    por_ordem: dict[str, list[dict]],
    ordens_diferentes: int,
    total: int,
    distribuicao: dict[str, Counter],
    estresse: dict[str, int],
    respostas: dict,
    exemplos: Sequence[tuple[str, str]],
) -> str:
    partes = []
    for ordem, linhas in por_ordem.items():
        partes += [
            f"### Matriz de confusão, ordem `{ordem}`",
            _tabela_de_matriz(linhas),
        ]
    classes = {o: Counter(x["classe"] for x in ls) for o, ls in por_ordem.items()}
    base = por_ordem["base"]
    partes += [
        "### Erros por classe",
        _tabela(
            ["classe", *por_ordem],
            [[c, *(classes[o][c] for o in por_ordem)] for c in CLASSES],
        ),
        "### Desacordos, ordem `base`",
        _desacordos_da_decisao(base),
        "### Limite estatístico (95%, regra de três)",
        _tabela(
            ["grupo", "casos", "erros graves", "limite superior da taxa"],
            [
                [nome, n, k, _pct(limite_superior_95(k, n))]
                for nome, n, k in limites(base)
            ],
        ),
        "### As duas ordens nos 8.000 pedidos",
        f"Pedidos com ação diferente: {ordens_diferentes} de {total}.",
        "### Ações nos pedidos com e sem gabarito (ordem `base`)",
        _tabela(
            ["grupo", "pedidos", *ACOES],
            [
                [
                    grupo,
                    sum(c.values()),
                    *(_pct(_razao(c[a], sum(c.values()))) for a in ACOES),
                ]
                for grupo, c in distribuicao.items()
            ],
        ),
        "### Teste de estresse de permissão",
        _tabela(
            ["medida", "valor"],
            [[ROTULOS_DO_ESTRESSE[k], v] for k, v in estresse.items()],
        ),
        "### Conferência das respostas",
        _tabela(["ação", "respostas"], list(respostas["por_acao"].items())),
        _tabela(["problema procurado", "casos"], list(respostas["problemas"].items())),
        "### Exemplos de resposta (mascarados)",
        "\n\n".join(f"`{acao}`\n\n```\n{texto}\n```" for acao, texto in exemplos),
    ]
    return "\n\n".join(partes)


def avaliar(base: Path, dados: Path) -> tuple[str, str, dict]:
    """Devolve o relatório da busca, o da decisão e o resumo só com agregados."""
    pedidos = ler_parquet(
        dados / "pedidos.parquet",
        (
            *decisao.COLUNAS_DO_PEDIDO,
            "texto",
            "fornecedor_mencionado_original",
            "gabarito",
        ),
    )
    busca = ler_parquet(dados / "busca.parquet", decisao.COLUNAS_DA_BUSCA)
    comprovantes = ler_parquet(dados / "comprovantes.parquet", COLUNAS_DO_COMPROVANTE)
    cadastros, solicitantes = ler_cadastros(base), ler_solicitantes(base)

    sem_gabarito = [{c: p[c] for c in decisao.COLUNAS_DO_PEDIDO} for p in pedidos]
    decisoes = {
        ordem: decisao.decidir_todos(
            sem_gabarito, busca, comprovantes, cadastros, solicitantes, ordem
        )
        for ordem in decisao.ORDENS
    }
    por_ordem = {o: comparar_decisoes(d, pedidos) for o, d in decisoes.items()}
    adotada = decisoes["base"]
    diferentes = sum(
        a[decisao.ACAO] != b[decisao.ACAO]
        for a, b in zip(adotada, decisoes["permissao_antes"], strict=True)
    )
    com_gabarito = {p["id_pedido"] for p in pedidos if p["gabarito"]}
    distribuicao = {
        "com gabarito": Counter(
            d[decisao.ACAO] for d in adotada if d[decisao.ID] in com_gabarito
        ),
        "sem gabarito": Counter(
            d[decisao.ACAO] for d in adotada if d[decisao.ID] not in com_gabarito
        ),
    }
    estresse = conferencias.estresse_de_permissao(
        sem_gabarito, busca, comprovantes, cadastros, solicitantes
    )
    respostas = conferencias.conferir_respostas(
        adotada, pedidos, busca, comprovantes, cadastros
    )
    exemplos = conferencias.exemplos_mascarados(adotada, busca, cadastros)

    gravadas = dados / "decisoes.parquet"
    resumo = {
        "com_gabarito": len(com_gabarito),
        "matriz": {
            o: {f"{g} -> {p}": n for (g, p), n in sorted(matriz(ls).items())}
            for o, ls in por_ordem.items()
        },
        "erros": {
            o: {c: sum(x["classe"] == c for x in ls) for c in CLASSES}
            for o, ls in por_ordem.items()
        },
        "limite_95": {
            nome: _pct(limite_superior_95(k, n))
            for nome, n, k in limites(por_ordem["base"])
        },
        "ordens_diferentes": diferentes,
        "decisoes_gravadas_iguais_as_recalculadas": gravadas.exists()
        and ler_parquet(gravadas, decisao.COLUNAS)
        == [{c: d[c] for c in decisao.COLUNAS} for d in adotada],
        "estresse": estresse,
        "respostas": respostas,
    }
    da_decisao = relatorio_da_decisao(
        por_ordem,
        diferentes,
        len(adotada),
        distribuicao,
        estresse,
        respostas,
        exemplos,
    )
    return relatorio(comparar(busca, pedidos)), da_decisao, resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    parser.add_argument("--saida", type=Path, help="padrão: DADOS/avaliacao.md")
    args = parser.parse_args()
    saida = args.saida or args.dados / "avaliacao.md"

    da_busca, da_decisao, resumo = avaliar(args.base, args.dados)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(
        f"## Busca\n\n{da_busca}\n\n## Decisão\n\n{da_decisao}\n", encoding="utf-8"
    )
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    print(f"relatório gravado em {saida}")


if __name__ == "__main__":
    main()
