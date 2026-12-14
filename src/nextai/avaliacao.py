"""Compara a busca com o gabarito de treino. Só mede: nada aqui altera a busca.

Uso: PYTHONPATH=src python -m nextai.avaliacao [--dados DIR]
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from nextai.busca import ler_parquet
from nextai.pedidos.leitor_eml import separar_assinatura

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
    return re.sub(r"\d", "9", corpo)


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    busca = ler_parquet(
        args.dados / "busca.parquet",
        (
            "id_pedido",
            "status_busca",
            "resolucao_fornecedor",
            "protocolos_candidatos",
            "protocolo",
            "arquivo",
        ),
    )
    pedidos = ler_parquet(
        args.dados / "pedidos.parquet",
        ("id_pedido", "texto", "fornecedor_mencionado_original", "gabarito"),
    )
    print(relatorio(comparar(busca, pedidos)))


if __name__ == "__main__":
    main()
