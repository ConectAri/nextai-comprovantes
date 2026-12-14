"""Gera o predicoes.csv com os pedidos sem gabarito e valida o arquivo.

Recalcula as decisões na ordem adotada (base). Do treino lê só os ids, para
excluí-los. O arquivo só é substituído se passar na validação.

Uso: PYTHONPATH=src python -m nextai.predicoes [--formato treino|estrito]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from pathlib import Path

import pandas as pd

from nextai import politica as regras
from nextai.busca import COLUNAS_DO_COMPROVANTE, chave_do_nome, ler_parquet
from nextai.cadastros import ler_cadastros, ler_solicitantes
from nextai.decisao import (
    ACAO,
    ARQUIVO,
    COLUNAS,
    COLUNAS_DA_BUSCA,
    COLUNAS_DO_PEDIDO,
    ID,
    JUSTIFICATIVA,
    PROTOCOLO,
    RESPOSTA,
    decidir_todos,
)
from nextai.mascaramento import MAX_LINHAS, RE_DATA, RE_SEQUENCIA, RE_VALOR

TOTAL_ESPERADO = 7800
FORMATOS = ("treino", "estrito")
ARQUIVO_DO_TREINO = "treino/respostas_treino.csv"
ACOES = (regras.ENVIAR, regras.PEDIR, regras.ESCALAR)
# Listas de protocolos como no treino (D-028): "A | B", cortadas com " | ...".
SEPARADOR = " | "
CORTE = "..."
MAX_PROTOCOLOS = 6
# Escaladas em que o pagamento foi identificado e falta a permissão.
REGRAS_DE_PERMISSAO = ("regra_1", "regra_2", "observacao_financeiro")

RE_ID = r"PED-\d{4}"
RE_PROTOCOLO = r"PAG-\d{4}-\d{6}"
RE_EMAIL = r"[^\s@]+@[^\s@]+\.[^\s@]+"
RE_CNPJ = r"\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}"
# Colunas de texto livre; as outras têm formato fechado, conferido à parte.
TEXTO_LIVRE = (JUSTIFICATIVA, RESPOSTA)


class SaidaInvalida(ValueError):
    """O arquivo não pode ser entregue. A mensagem não repete valores."""


# ------------------------------------------------------------------ montagem


def ids_do_gabarito(base: Path) -> frozenset[str]:
    """Só a coluna de id: as respostas do treino não entram aqui."""
    with (base / ARQUIVO_DO_TREINO).open(encoding="utf-8-sig", newline="") as treino:
        return frozenset(linha[ID] for linha in csv.DictReader(treino))


def protocolo_e_arquivo(decisao: dict, formato: str = "treino") -> tuple[str, str]:
    """O que vai nas duas colunas (D-028). Só a coluna `acao` autoriza envio."""
    if decisao[ACAO] == regras.ENVIAR:
        return decisao[PROTOCOLO], decisao[ARQUIVO]
    if formato == "estrito":
        return "", ""
    if decisao[ACAO] == regras.ESCALAR:
        identificado = decisao["protocolo_identificado"]
        if identificado and decisao["regra_aplicada"] in REGRAS_DE_PERMISSAO:
            return identificado, decisao["arquivo_identificado"]
        return "", ""
    candidatos = sorted(decisao["protocolos_candidatos"])
    if len(candidatos) < 2:
        return "", ""
    corte = [CORTE] if len(candidatos) > MAX_PROTOCOLOS else []
    return SEPARADOR.join(candidatos[:MAX_PROTOCOLOS] + corte), ""


def montar_linhas(
    decisoes: Iterable[dict], excluidos: Collection[str], formato: str = "treino"
) -> list[dict]:
    """As linhas do arquivo, em ordem de id, sem os pedidos do gabarito."""
    linhas = []
    for decisao in sorted(decisoes, key=lambda d: d[ID]):
        if decisao[ID] in excluidos:
            continue
        protocolo, arquivo = protocolo_e_arquivo(decisao, formato)
        linha = {coluna: decisao[coluna] or "" for coluna in COLUNAS}
        linhas.append(linha | {PROTOCOLO: protocolo, ARQUIVO: arquivo})
    return linhas


def gravar_csv(linhas: Sequence[dict], caminho: Path) -> None:
    """UTF-8 sem BOM, fim de linha LF, aspas só quando necessário."""
    with caminho.open("w", encoding="utf-8", newline="") as saida:
        escritor = csv.DictWriter(saida, COLUNAS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


# ------------------------------------------------------------------ validação


def _palavras(texto: str) -> str:
    """Como a chave de nome, mas ponto separa: 'ana.silva' também é 'ANA SILVA'."""
    return chave_do_nome(re.sub(r"[._]", " ", texto))


def _problemas_da_linha(
    linha: dict, nomes: Collection[str], arquivos: Collection[str]
) -> Iterable[str]:
    if not re.fullmatch(RE_ID, linha[ID]):
        yield "id_pedido fora do formato"
    if linha[ACAO] not in ACOES:
        yield "ação desconhecida"
    if linha[ACAO] == regras.ENVIAR:
        if not linha[PROTOCOLO] or not linha[ARQUIVO]:
            yield "enviar sem protocolo ou sem arquivo"
        if SEPARADOR in linha[PROTOCOLO]:
            yield "enviar com mais de um protocolo"
    itens = linha[PROTOCOLO].split(SEPARADOR) if linha[PROTOCOLO] else []
    if any(item != CORTE and not re.fullmatch(RE_PROTOCOLO, item) for item in itens):
        yield "protocolo fora do formato"
    if linha[ARQUIVO] and linha[ARQUIVO] not in arquivos:
        yield "arquivo que não existe na base"
    if len(linha[RESPOSTA].splitlines()) > MAX_LINHAS:
        yield f"resposta_rascunho com mais de {MAX_LINHAS} linhas"

    for coluna, valor in linha.items():
        if re.search(RE_EMAIL, valor):
            yield f"e-mail na coluna {coluna}"
        if re.search(RE_CNPJ, valor):
            yield f"CNPJ na coluna {coluna}"
        normalizado = f" {_palavras(valor)} "
        if any(f" {nome} " in normalizado for nome in nomes):
            yield f"nome de solicitante na coluna {coluna}"
        if coluna in TEXTO_LIVRE:  # data e valor saem antes da contagem de dígitos
            resto = re.sub(RE_VALOR, "x", re.sub(RE_DATA, "x", valor))
            if re.search(RE_SEQUENCIA, resto):
                yield f"sequência longa de dígitos na coluna {coluna}"


def validar(
    caminho: Path,
    *,
    excluidos: Collection[str],
    nomes: Iterable[str],
    arquivos: Collection[str],
    total: int = TOTAL_ESPERADO,
) -> None:
    """Lê o arquivo como quem vai recebê-lo. Levanta SaidaInvalida."""
    conteudo = caminho.read_bytes()
    if conteudo.startswith(b"\xef\xbb\xbf") or b"\r" in conteudo:
        raise SaidaInvalida("esperado UTF-8 sem BOM e fim de linha LF")
    texto = conteudo.decode("utf-8")
    cabecalho, *registros = list(csv.reader(io.StringIO(texto))) or [[]]
    if cabecalho != list(COLUNAS):
        raise SaidaInvalida(f"cabeçalho diferente de {','.join(COLUNAS)}")
    if len(registros) != total:
        raise SaidaInvalida(f"esperadas {total} linhas, lidas {len(registros)}")
    if any(len(registro) != len(COLUNAS) for registro in registros):
        raise SaidaInvalida("linha com número errado de colunas")
    tabela = pd.read_csv(io.StringIO(texto), dtype=str, keep_default_na=False)
    if len(tabela) != total or tabela.values.tolist() != registros:
        raise SaidaInvalida("pandas e o módulo csv leem o arquivo de formas diferentes")

    chaves = {chave for nome in nomes if (chave := _palavras(nome))}
    ids = Counter(registro[0] for registro in registros)
    onde: dict[str, list[int]] = {}
    for numero, registro in enumerate(registros, start=1):
        linha = dict(zip(COLUNAS, registro, strict=True))
        problemas = list(_problemas_da_linha(linha, chaves, arquivos))
        if ids[linha[ID]] > 1:
            problemas.append("id_pedido repetido")
        if linha[ID] in excluidos:
            problemas.append("pedido do gabarito no arquivo")
        for problema in problemas:
            onde.setdefault(problema, []).append(numero)
    if onde:
        raise SaidaInvalida(
            "; ".join(
                f"{problema}: {len(n)} linha(s), a 1ª é a {n[0]}"
                for problema, n in onde.items()
            )
        )


def publicar(linhas: Sequence[dict], destino: Path, **criterios) -> str:
    """Grava ao lado, valida e só então substitui. Devolve o SHA-256."""
    rascunho = destino.with_name(destino.name + ".tmp")
    try:
        gravar_csv(linhas, rascunho)
        validar(rascunho, **criterios)
        rascunho.replace(destino)
    finally:
        rascunho.unlink(missing_ok=True)
    return hashlib.sha256(destino.read_bytes()).hexdigest()


# ------------------------------------------------------------------ agregados


def resumir(
    decisoes: Sequence[dict], origens: dict[str, str], linhas: Sequence[dict]
) -> dict[str, object]:
    """Só contagens, dos pedidos que entraram no arquivo."""
    no_arquivo = {linha[ID] for linha in linhas}
    dentro = [d for d in decisoes if d[ID] in no_arquivo]

    def contar(chave) -> dict:
        return dict(sorted(Counter(map(chave, dentro)).items()))

    return {
        "linhas": len(linhas),
        "acao": contar(lambda d: d[ACAO]),
        "regra": contar(lambda d: d["regra_aplicada"]),
        "acao_e_regra": contar(lambda d: f"{d[ACAO]} | {d['regra_aplicada']}"),
        "origem": contar(lambda d: origens[d[ID]]),
        "origem_e_acao": contar(lambda d: f"{origens[d[ID]]} | {d[ACAO]}"),
        "escalonamentos": sum(d[ACAO] == regras.ESCALAR for d in dentro),
        "com_protocolo_por_acao": dict(
            sorted(Counter(x[ACAO] for x in linhas if x[PROTOCOLO]).items())
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    parser.add_argument("--saida", type=Path, default=Path("predicoes.csv"))
    parser.add_argument(
        "--formato",
        choices=FORMATOS,
        default="treino",
        help="estrito: protocolo e arquivo só em enviar",
    )
    args = parser.parse_args()

    pedidos = ler_parquet(args.dados / "pedidos.parquet", COLUNAS_DO_PEDIDO)
    comprovantes = ler_parquet(
        args.dados / "comprovantes.parquet", COLUNAS_DO_COMPROVANTE
    )
    solicitantes = ler_solicitantes(args.base)
    decisoes = decidir_todos(
        pedidos,
        ler_parquet(args.dados / "busca.parquet", COLUNAS_DA_BUSCA),
        comprovantes,
        ler_cadastros(args.base),
        solicitantes,
        "base",
    )
    excluidos = ids_do_gabarito(args.base)
    linhas = montar_linhas(decisoes, excluidos, args.formato)
    resumo = publicar(
        linhas,
        args.saida,
        excluidos=excluidos,
        nomes={p["solicitante_nome"] or "" for p in pedidos}
        | {s.nome for s in solicitantes},
        arquivos={c["arquivo"] for c in comprovantes},
    )
    origens = {p["id_pedido"]: p["origem"] for p in pedidos}
    print(json.dumps(resumir(decisoes, origens, linhas), ensure_ascii=False, indent=2))
    print(f"validado e gravado em {args.saida} ({args.formato})")
    print(f"sha256: {resumo}")


if __name__ == "__main__":
    main()
