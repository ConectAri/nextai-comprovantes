"""Busca o comprovante de cada pedido.

Só identifica candidatos: não decide a ação, não checa permissão e não redige resposta.
Não lê o gabarito nem as colunas de conta bancária.

Uso: PYTHONPATH=src python -m nextai.busca [--base DIR] [--dados DIR]
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from rapidfuzz import fuzz, process

from nextai.cadastros import Cadastros, ler_cadastros

LIMIAR_NOME = 85  # D-004
MARGEM_NOME = 10  # sobre o segundo nome mais parecido (D-021)
CENTRO_DA_FOLHA = "CC-RH-02"  # regra 1
# Marca o pedido cujo nome ambíguo foi resolvido pela alternativa A da D-021.
FLAG_POR_DATA_E_VALOR = "fornecedor_aproximado_por_data_e_valor"

COLUNAS_DO_COMPROVANTE = (
    "protocolo",
    "data",
    "valor",
    "cnpj",
    "favorecido",
    "centro_custo",
    "forma",
    "via",
    "arquivo",
    "aba",
    "linha",
    "elegivel_envio",
    "defeitos",
)
# Sem a coluna `gabarito`: a busca não tem como depender dele.
COLUNAS_DO_PEDIDO = (
    "id_pedido",
    "fornecedor_mencionado",
    "data_mencionada_min",
    "data_mencionada_max",
    "valor_mencionado_min",
    "valor_mencionado_max",
    "menciona_folha",
    "defeitos",
)
# Com um destes, parte do que foi pedido ficou de fora da extração: não dá para filtrar.
DEFEITOS_QUE_IMPEDEM = frozenset(
    {
        "varios_fornecedores",
        "varias_datas",
        "varios_valores",
        "data_invalida",
        "data_relativa_nao_suportada",
        "numero_nao_extraido",
    }
)
ESQUEMA = pa.schema(
    [
        ("id_pedido", pa.string()),
        ("status_busca", pa.string()),
        ("resolucao_fornecedor", pa.string()),
        ("fornecedor_cnpj", pa.string()),
        ("similaridade_nome", pa.float32()),
        ("n_candidatos", pa.int32()),
        ("protocolos_candidatos", pa.list_(pa.string())),
        ("protocolo", pa.string()),
        ("arquivo", pa.string()),
        ("aba", pa.string()),
        ("linha", pa.int32()),
        ("flags", pa.list_(pa.string())),
    ]
)


def chave_do_nome(nome: str | None) -> str:
    """Sem acento, caixa e pontuação: 'Água & Cia. S.A.' vira 'AGUA CIA SA'."""
    plano = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode()
    sem_pontos = plano.upper().replace(".", "").replace("'", "")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", sem_pontos).split())


# ------------------------------------------------------------------ pagamentos


@dataclass(frozen=True)
class Pagamento:
    """Um protocolo com suas cópias e vias, ou um registro sem protocolo."""

    protocolo: str | None
    data: date | None
    valor: Decimal | None
    cnpj: str | None
    conflito: bool  # cópias com data, valor ou CNPJ diferentes
    registros: tuple[dict, ...]

    def escolhido(self) -> dict | None:
        """O registro a enviar: 2ª via primeiro, depois o mais completo.

        None quando o pagamento não pode ser enviado (D-010, D-013, D-014).
        """
        if not self.protocolo or self.conflito or None in (self.data, self.valor):
            return None
        elegiveis = [r for r in self.registros if r["elegivel_envio"]]
        if not elegiveis:
            return None

        def preferencia(r: dict) -> tuple:
            campos = ("data", "valor", "cnpj", "centro_custo", "forma")
            vazios = sum(r[c] is None for c in campos)
            return -(r["via"] or 0), vazios, r["arquivo"], r["aba"] or "", r["linha"]

        return min(elegiveis, key=preferencia)


def _consolidar(protocolo: str | None, registros: list[dict]) -> Pagamento:
    """Cada campo vale o que alguma cópia informa; informações diferentes: conflito."""
    valores = {
        campo: {r[campo] for r in registros if r[campo] is not None}
        for campo in ("data", "valor", "cnpj")
    }
    unico = {c: next(iter(v)) if len(v) == 1 else None for c, v in valores.items()}
    conflito = any(len(v) > 1 for v in valores.values())
    return Pagamento(protocolo, conflito=conflito, registros=tuple(registros), **unico)


def _sem_data_impossivel(registro: dict) -> dict:
    """Pagamento não tem data no futuro: ela conta como ausente (D-023)."""
    if "data_no_futuro" in (registro.get("defeitos") or ()):
        return {**registro, "data": None}
    return registro


def agrupar_pagamentos(comprovantes: Iterable[dict]) -> list[Pagamento]:
    por_protocolo: defaultdict[str, list[dict]] = defaultdict(list)
    avulsos = []
    for registro in map(_sem_data_impossivel, comprovantes):
        if registro["protocolo"]:
            por_protocolo[registro["protocolo"]].append(registro)
        else:
            avulsos.append(_consolidar(None, [registro]))
    return [_consolidar(p, r) for p, r in por_protocolo.items()] + avulsos


@dataclass(frozen=True)
class Indice:
    por_cnpj: dict[str, list[Pagamento]]
    sem_cnpj_por_nome: dict[str, list[Pagamento]]

    def do_fornecedor(self, cnpj: str, nome: str) -> list[Pagamento]:
        """Pelo CNPJ; comprovante sem CNPJ só entra pelo nome exato."""
        return self.por_cnpj.get(cnpj, []) + self.sem_cnpj_por_nome.get(nome, [])


def indexar(pagamentos: Iterable[Pagamento]) -> Indice:
    por_cnpj: defaultdict[str, list[Pagamento]] = defaultdict(list)
    por_nome: defaultdict[str, list[Pagamento]] = defaultdict(list)
    for pagamento in pagamentos:
        if pagamento.cnpj:
            por_cnpj[pagamento.cnpj].append(pagamento)
            continue
        nomes = {chave_do_nome(r["favorecido"]) for r in pagamento.registros}
        for nome in nomes - {""}:
            por_nome[nome].append(pagamento)
    return Indice(dict(por_cnpj), dict(por_nome))


# ------------------------------------------------------------------ fornecedor


@dataclass(frozen=True)
class Fornecedores:
    cnpj_por_nome: dict[str, str]  # cadastro
    nome_por_cnpj: dict[str, str]  # cadastro, com o nome já em forma de chave
    nomes_de_fora: frozenset[str]  # pagos sem estar no cadastro: só concorrem
    folha: tuple[str, ...]  # CNPJs cujo centro padrão é o da folha
    # Cada nome pago fora do cadastro e seus CNPJs: só para contar pagamentos
    # concorrentes na alternativa A.
    cnpjs_de_fora: dict[str, tuple[str, ...]] = field(default_factory=dict)


def montar_fornecedores(
    cadastros: Cadastros, comprovantes: Iterable[dict]
) -> Fornecedores:
    nome_por_cnpj = {c: chave_do_nome(n) for c, n in cadastros.nome_por_cnpj.items()}
    cnpj_por_nome = {nome: cnpj for cnpj, nome in nome_por_cnpj.items()}
    if len(cnpj_por_nome) != len(nome_por_cnpj):
        raise ValueError("razões sociais repetidas no cadastro")
    de_fora: defaultdict[str, Counter] = defaultdict(Counter)
    for r in comprovantes:
        if r["cnpj"] and r["cnpj"] not in nome_por_cnpj:
            de_fora[r["cnpj"]][chave_do_nome(r["favorecido"])] += 1
    nome_de_fora = {cnpj: c.most_common(1)[0][0] for cnpj, c in de_fora.items()}
    nomes_de_fora = frozenset(set(nome_de_fora.values()) - set(cnpj_por_nome) - {""})
    cnpjs_de_fora: defaultdict[str, list[str]] = defaultdict(list)
    for cnpj, nome in nome_de_fora.items():
        if nome in nomes_de_fora:
            cnpjs_de_fora[nome].append(cnpj)
    return Fornecedores(
        cnpj_por_nome,
        nome_por_cnpj,
        nomes_de_fora,
        tuple(
            cnpj
            for cnpj, centro in cadastros.centro_padrao_por_cnpj.items()
            if centro == CENTRO_DA_FOLHA
        ),
        {nome: tuple(cnpjs) for nome, cnpjs in cnpjs_de_fora.items()},
    )


def _data_bate(pagamento: Pagamento, pedido: dict) -> bool | None:
    """None: o pedido não tem data ou o pagamento não informa a sua."""
    if pedido["data_mencionada_min"] is None or pagamento.data is None:
        return None
    inicio, fim = pedido["data_mencionada_min"], pedido["data_mencionada_max"]
    return inicio <= pagamento.data <= fim


def _valor_bate(pagamento: Pagamento, pedido: dict) -> bool | None:
    if pedido["valor_mencionado_min"] is None or pagamento.valor is None:
        return None
    minimo, maximo = pedido["valor_mencionado_min"], pedido["valor_mencionado_max"]
    return minimo <= pagamento.valor <= maximo


def compativel(pagamento: Pagamento, pedido: dict) -> bool:
    """Nada contradiz e ao menos um dado do pedido confere (D-022).

    Exceção: em pedido sem valor, o pagamento sem data também pode ser o pedido.
    """
    resultados = _data_bate(pagamento, pedido), _valor_bate(pagamento, pedido)
    if False in resultados:
        return False
    so_data = pedido["valor_mencionado_min"] is None
    return True in resultados or (so_data and pagamento.data is None)


def confirmado(pagamento: Pagamento, pedido: dict) -> bool:
    """A data ou o valor confere. É o que confirma um nome aproximado (D-004)."""
    return True in (_data_bate(pagamento, pedido), _valor_bate(pagamento, pedido))


@dataclass(frozen=True)
class Resolucao:
    tipo: str  # exato, aproximado, folha, ambiguo, nao_encontrado ou nao_mencionado
    cnpjs: tuple[str, ...] = ()
    similaridade: float | None = None
    flags: tuple[str, ...] = ()


def _resolver_pelo_nome(
    pedido: dict, fornecedores: Fornecedores, indice: Indice
) -> Resolucao:
    """Nome aproximado exige candidato único, margem e confirmação, os três juntos."""
    nome = chave_do_nome(pedido["fornecedor_mencionado"])
    if pedido["menciona_folha"]:
        if nome:
            return Resolucao("ambiguo", fornecedores.folha)
        return Resolucao("folha", fornecedores.folha)
    if not nome:
        return Resolucao("nao_mencionado")
    if cnpj := fornecedores.cnpj_por_nome.get(nome):
        return Resolucao("exato", (cnpj,))

    universo = [*fornecedores.cnpj_por_nome, *fornecedores.nomes_de_fora]
    parecidos = process.extract(nome, universo, scorer=fuzz.ratio, limit=None)
    melhor, nota, _ = parecidos[0]
    segunda = parecidos[1][1] if len(parecidos) > 1 else 0
    if nota < LIMIAR_NOME:
        return Resolucao("nao_encontrado", similaridade=nota)
    if segunda >= LIMIAR_NOME or nota - segunda < MARGEM_NOME:
        cnpjs = tuple(
            fornecedores.cnpj_por_nome[n]
            for n, s, _ in parecidos
            if s >= LIMIAR_NOME and n in fornecedores.cnpj_por_nome
        )
        return Resolucao("ambiguo", cnpjs, nota)
    cnpj = fornecedores.cnpj_por_nome.get(melhor)
    if cnpj is None:
        return Resolucao(
            "nao_encontrado", similaridade=nota, flags=("nome_fora_do_cadastro",)
        )
    pagamentos = indice.do_fornecedor(cnpj, melhor)
    if not any(confirmado(p, pedido) for p in pagamentos):
        return Resolucao(
            "nao_encontrado", similaridade=nota, flags=("nome_sem_confirmacao",)
        )
    return Resolucao("aproximado", (cnpj,), nota)


def _com_data_e_valor(pagamentos: Iterable[Pagamento], pedido: dict) -> list[Pagamento]:
    """Os pagamentos em que a data e o valor, os dois, conferem com o pedido."""
    return [p for p in pagamentos if _data_bate(p, pedido) and _valor_bate(p, pedido)]


def _aceitar_por_data_e_valor(
    pedido: dict, fornecedores: Fornecedores, indice: Indice
) -> Resolucao | None:
    """Alternativa A da D-021, só para o nome que a regra de sempre deixou ambíguo.

    Entre os nomes com similaridade de 85 ou mais, aceita se exatamente um tem
    pagamento com data E valor compatíveis, se ele está no cadastro e se tem um único
    pagamento assim. Um nome pago fora do cadastro também conta como concorrente se
    tem um pagamento assim, mas nunca é aceito.
    """
    nome = chave_do_nome(pedido["fornecedor_mencionado"])
    universo = [*fornecedores.cnpj_por_nome, *fornecedores.nomes_de_fora]
    com_pagamento = []
    for outro, nota, _ in process.extract(
        nome, universo, scorer=fuzz.ratio, limit=None
    ):
        if nota < LIMIAR_NOME:
            continue
        cnpj = fornecedores.cnpj_por_nome.get(outro)  # None: nome de fora
        donos = (cnpj,) if cnpj else fornecedores.cnpjs_de_fora.get(outro, ())
        pagamentos = _com_data_e_valor(
            (p for dono in donos for p in indice.do_fornecedor(dono, outro)), pedido
        )
        if pagamentos:
            com_pagamento.append((cnpj, nota, pagamentos))
    if len(com_pagamento) != 1:
        return None
    cnpj, nota, pagamentos = com_pagamento[0]
    if cnpj is None or len(pagamentos) != 1:
        return None
    return Resolucao("aproximado", (cnpj,), nota, (FLAG_POR_DATA_E_VALOR,))


def resolver_fornecedor(
    pedido: dict,
    fornecedores: Fornecedores,
    indice: Indice,
    *,
    alternativa_a: bool = True,
) -> Resolucao:
    """A regra do nome (D-004, D-021); se ela deixar o nome ambíguo, tenta a A.

    A resolução que a regra de sempre não deixa ambígua nunca muda. `alternativa_a`
    falso reproduz a regra de antes da A, para medir (scripts/medir_nome_ambiguo.py).
    """
    resolucao = _resolver_pelo_nome(pedido, fornecedores, indice)
    if alternativa_a and resolucao.tipo == "ambiguo" and not pedido["menciona_folha"]:
        return _aceitar_por_data_e_valor(pedido, fornecedores, indice) or resolucao
    return resolucao


# ------------------------------------------------------------------ busca


def buscar(
    pedido: dict,
    fornecedores: Fornecedores,
    indice: Indice,
    *,
    alternativa_a: bool = True,
) -> dict:
    resolucao = resolver_fornecedor(
        pedido, fornecedores, indice, alternativa_a=alternativa_a
    )
    flags = list(resolucao.flags)
    candidatos: list[Pagamento] = []
    escolhido = None

    impedido = bool(DEFEITOS_QUE_IMPEDEM & set(pedido["defeitos"] or ()))
    sem_dados = (
        pedido["data_mencionada_min"] is None and pedido["valor_mencionado_min"] is None
    )
    if impedido or sem_dados or resolucao.tipo == "nao_mencionado":
        status = "sem_informacao_minima"  # regra 6: sem filtrar
        if impedido:
            flags.append("pedido_com_informacao_nao_usada")
    else:
        candidatos = [
            p
            for cnpj in resolucao.cnpjs
            for p in indice.do_fornecedor(cnpj, fornecedores.nome_por_cnpj[cnpj])
            if compativel(p, pedido)
        ]
        # Pagamentos sem data, sozinhos, não contam como achado (D-022).
        achou = any(confirmado(p, pedido) for p in candidatos)
        if achou and (resolucao.tipo == "ambiguo" or len(candidatos) > 1):
            status = "multiplos"
        elif achou and (escolhido := candidatos[0].escolhido()):
            status = "unico"
        else:
            status = "nenhum"
            if candidatos and resolucao.tipo != "ambiguo":
                flags.append("so_candidato_inelegivel")

    flags += _flags(pedido, resolucao, candidatos, escolhido)
    return {
        "id_pedido": pedido["id_pedido"],
        "status_busca": status,
        "resolucao_fornecedor": resolucao.tipo,
        "fornecedor_cnpj": resolucao.cnpjs[0]
        if resolucao.tipo in ("exato", "aproximado", "folha")
        and len(resolucao.cnpjs) == 1
        else None,
        "similaridade_nome": resolucao.similaridade,
        "n_candidatos": len(candidatos),
        "protocolos_candidatos": sorted(p.protocolo for p in candidatos if p.protocolo),
        "protocolo": escolhido["protocolo"] if escolhido else None,
        "arquivo": escolhido["arquivo"] if escolhido else None,
        "aba": escolhido["aba"] if escolhido else None,
        "linha": escolhido["linha"] if escolhido else None,
        "flags": flags,
    }


def _flags(
    pedido: dict,
    resolucao: Resolucao,
    candidatos: Sequence[Pagamento],
    escolhido: dict | None,
) -> list[str]:
    valor_em_faixa = pedido["valor_mencionado_min"] != pedido["valor_mencionado_max"]
    data_em_periodo = pedido["data_mencionada_min"] != pedido["data_mencionada_max"]
    condicoes = {
        "folha": pedido["menciona_folha"],
        "fornecedor_aproximado": resolucao.tipo == "aproximado",
        "confirmado_so_por_periodo": resolucao.tipo == "aproximado"
        and data_em_periodo
        and pedido["valor_mencionado_min"] is None,
        "fornecedor_ambiguo": resolucao.tipo == "ambiguo",
        "valor_na_faixa": bool(candidatos) and valor_em_faixa,
        "data_por_periodo": bool(candidatos) and data_em_periodo,
        "candidato_sem_protocolo": any(not p.protocolo for p in candidatos),
        "candidato_inelegivel": any(p.escolhido() is None for p in candidatos),
        "comprovante_sem_cnpj": bool(escolhido) and escolhido["cnpj"] is None,
    }
    return [flag for flag, vale in condicoes.items() if vale]


def buscar_todos(
    pedidos: Iterable[dict], comprovantes: Sequence[dict], cadastros: Cadastros
) -> list[dict]:
    """Indexa uma vez; cada pedido só olha os pagamentos do seu fornecedor."""
    fornecedores = montar_fornecedores(cadastros, comprovantes)
    indice = indexar(agrupar_pagamentos(comprovantes))
    return [buscar(pedido, fornecedores, indice) for pedido in pedidos]


def resumir(resultados: Sequence[dict]) -> dict[str, object]:
    """Só agregados: pode ir para o terminal sem expor dados."""

    def contar(chave: str) -> dict:
        return dict(Counter(r[chave] for r in resultados).most_common())

    return {
        "pedidos": len(resultados),
        "status_busca": contar("status_busca"),
        "resolucao_fornecedor": contar("resolucao_fornecedor"),
        "flags": dict(Counter(f for r in resultados for f in r["flags"]).most_common()),
    }


def gravar_parquet(resultados: Sequence[dict], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(list(resultados), schema=ESQUEMA), caminho)


def ler_parquet(caminho: Path, colunas: Sequence[str]) -> list[dict]:
    return pq.read_table(caminho, columns=list(colunas)).to_pylist()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    resultados = buscar_todos(
        ler_parquet(args.dados / "pedidos.parquet", COLUNAS_DO_PEDIDO),
        ler_parquet(args.dados / "comprovantes.parquet", COLUNAS_DO_COMPROVANTE),
        ler_cadastros(args.base),
    )
    print(json.dumps(resumir(resultados), ensure_ascii=False, indent=2))
    gravar_parquet(resultados, args.dados / "busca.parquet")
    print(f"gravado em {args.dados / 'busca.parquet'}")


if __name__ == "__main__":
    main()
