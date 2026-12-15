"""Remede a D-021 (nome aproximado) nos pedidos sem gabarito.

Uso: PYTHONPATH=src python scripts/medir_nome_ambiguo.py [--base DIR] [--dados DIR]

Desde a adoção da alternativa A, a busca real (`nextai.busca`) já aplica a A como
segundo caminho. O script mede (a) o nome ambíguo na regra de antes da A, (b) quantos
pedidos a A e a B resolveriam e (c) o teste de risco, este nas duas leituras abaixo.
Só lê o cadastro, os parquets de `data/processed` (rode o pipeline antes) e os ids do
treino; não grava nada e imprime só contagens: nenhum nome, id de pedido, e-mail ou
CNPJ. Sai com código 1 se alguma contagem diferir do esperado e não altera nenhum
documento.

Três fontes de medida, para uma conferir a outra:

- A busca real, com a A (`buscar`), e sem ela (`buscar(..., alternativa_a=False)`,
  a regra de antes). A busca real é a medida de "pagamentos errados escolhidos".
- A reimplementação da A e da B neste arquivo (`alternativa_a`, `alternativa_b`),
  que existe para a B (não adotada) e para conferir a A da busca real.

Definições (a D-021 não detalha todos os pontos):

- Pedidos sem gabarito: todos os que não estão no treino. Do treino só vêm os ids.
- (a) Nome ambíguo: a regra de antes da A resolve o fornecedor como "ambiguo". "Um só
  pagamento compatível": `n_candidatos == 1`.
- "Pagamento com data e valor compatíveis": a data cai na faixa de datas do pedido
  e o valor, na faixa de valores; os dois conferem (a busca aceita um só).
- Alternativa A: entre os nomes com similaridade 85 ou mais, aceita quando só um
  tem pagamento com data e valor compatíveis, esse fornecedor está no cadastro e
  tem um único pagamento assim. Um nome pago fora do cadastro conta como concorrente
  se tem um pagamento assim, mas nunca é aceito.
- Alternativa B (não adotada): aceita o nome mais parecido se tem 85 ou mais, tem 10
  pontos ou mais sobre o segundo, está no cadastro e tem um único pagamento com data
  e valor compatíveis.
- (b) "Resolveria": o pedido (não de folha) é ambíguo na regra de antes e a alternativa
  aceita um fornecedor.
- (c) Teste de risco: retira-se o fornecedor certo do universo de nomes. Como ele
  saiu, qualquer pagamento escolhido é errado. "Vizinho" é um nome com 85 ou mais de
  similaridade que sobra. Conta-se quantas vezes escolheriam um pagamento: a busca
  real (com a A), a A e a B reimplementadas, e a regra de antes (só informativo).
  Duas leituras de quais são os pedidos testados ("nome exato, data, valor e
  pagamento único", da D-021):
  - nova: nome exato do cadastro, pedido não de folha com data e valor, e o
    fornecedor tem exatamente um pagamento com data e valor compatíveis. É a leitura
    do script de medição da sessão 5 (`alternativas.py`), que ficou no diretório
    temporário da sessão e não foi versionado; o comando que o criou está no
    histórico da sessão 5. Na sessão 13, rodá-lo de novo deu os números da D-021
    (284, 110, 2.073, 1.563, 0 e 0). Esta é a versão versionada e testada dele.
  - anterior: nome exato com `status_busca == "unico"` e pedido de dia exato com
    valor. É a minha primeira leitura, a mais próxima da redação da D-021; fica só
    para comparação.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from rapidfuzz import fuzz, process

from nextai.busca import (
    COLUNAS_DO_COMPROVANTE,
    COLUNAS_DO_PEDIDO,
    FLAG_POR_DATA_E_VALOR,
    LIMIAR_NOME,
    MARGEM_NOME,
    Fornecedores,
    Indice,
    Pagamento,
    agrupar_pagamentos,
    buscar,
    chave_do_nome,
    indexar,
    ler_parquet,
    montar_fornecedores,
)
from nextai.cadastros import Cadastros, ler_cadastros
from nextai.predicoes import ids_do_gabarito

# Números da D-021, em docs/DECISOES.md, que a medição deve reproduzir. Os "erros da
# busca real" são a trava da adoção da A: precisam ser 0 nas duas leituras.
ESPERADO = {
    "ambiguos": 289,
    "ambiguos_um_pagamento": 271,
    "resolvidos_a": 284,
    "resolvidos_a_busca": 284,
    "resolvidos_b": 110,
    "risco_nova_pedidos": 2073,
    "risco_nova_com_vizinho": 1563,
    "risco_nova_erros_a": 0,
    "risco_nova_erros_b": 0,
    "risco_nova_erros_busca": 0,
    "risco_anterior_erros_busca": 0,
}
ROTULOS = {
    "ambiguos": "(a) nome ambíguo, regra de antes da A",
    "ambiguos_um_pagamento": "(a) deles, com um só pagamento compatível",
    "resolvidos_a": "(b) resolvidos pela A (reimplementação do script)",
    "resolvidos_a_busca": "(b) resolvidos pela A (busca real)",
    "resolvidos_b": "(b) resolvidos pela B (reimplementação do script)",
    "risco_nova_pedidos": "(c) risco, leitura nova: pedidos testados",
    "risco_nova_com_vizinho": "(c) risco, leitura nova: com vizinho de 85 ou mais",
    "risco_nova_erros_a": "(c) risco, leitura nova: pagamentos errados pela A",
    "risco_nova_erros_b": "(c) risco, leitura nova: pagamentos errados pela B",
    "risco_nova_erros_busca": "(c) risco, leitura nova: errados pela busca real",
    "risco_anterior_erros_busca": "(c) risco, leitura anterior: errados pela busca real",
}
MEDIDAS_DO_RISCO = (
    "pedidos",
    "com_vizinho",
    "erros_a",
    "erros_b",
    "erros_busca",
    "erros_antes",
)


@dataclass(frozen=True)
class Universo:
    fornecedores: Fornecedores
    indice: Indice


def montar_universo(cadastros: Cadastros, comprovantes: Sequence[dict]) -> Universo:
    fornecedores = montar_fornecedores(cadastros, comprovantes)
    return Universo(fornecedores, indexar(agrupar_pagamentos(comprovantes)))


def sem_o_fornecedor(universo: Universo, cnpj: str) -> Universo:
    """O universo sem o fornecedor (e, com ele, sem os seus pagamentos)."""
    f = universo.fornecedores
    sem = replace(
        f,
        cnpj_por_nome={n: c for n, c in f.cnpj_por_nome.items() if c != cnpj},
        nome_por_cnpj={c: n for c, n in f.nome_por_cnpj.items() if c != cnpj},
    )
    return replace(universo, fornecedores=sem)


def parecidos_com(nome: str, f: Fornecedores) -> list[tuple[str, float]]:
    """Os nomes do universo, do mais parecido ao menos, com a nota (rapidfuzz `ratio`)."""
    universo = [*f.cnpj_por_nome, *f.nomes_de_fora]
    achados = process.extract(nome, universo, scorer=fuzz.ratio, limit=None)
    return [(n, nota) for n, nota, _ in achados]


def bate_data_e_valor(pagamento: Pagamento, pedido: dict) -> bool:
    """Data e valor presentes dos dois lados, e os dois dentro da faixa do pedido."""
    campos = (
        pedido["data_mencionada_min"],
        pedido["valor_mencionado_min"],
        pagamento.data,
        pagamento.valor,
    )
    if any(c is None for c in campos):
        return False
    return (
        pedido["data_mencionada_min"] <= pagamento.data <= pedido["data_mencionada_max"]
        and pedido["valor_mencionado_min"]
        <= pagamento.valor
        <= pedido["valor_mencionado_max"]
    )


def pagamentos_compativeis(
    nome: str, pedido: dict, universo: Universo
) -> list[Pagamento]:
    """Pagamentos com data e valor compatíveis de um nome do cadastro ou de fora."""
    f = universo.fornecedores
    cnpj = f.cnpj_por_nome.get(nome)
    donos = (cnpj,) if cnpj else f.cnpjs_de_fora.get(nome, ())
    return [
        p
        for dono in donos
        for p in universo.indice.do_fornecedor(dono, nome)
        if bate_data_e_valor(p, pedido)
    ]


def alternativa_a(
    pedido: dict, parecidos: Sequence[tuple[str, float]], universo: Universo
) -> str | None:
    """Entre os nomes com 85 ou mais, o único do cadastro com um pagamento de data e valor."""
    com_pagamento = {
        nome: pagamentos
        for nome, nota in parecidos
        if nota >= LIMIAR_NOME
        and (pagamentos := pagamentos_compativeis(nome, pedido, universo))
    }
    if len(com_pagamento) != 1:
        return None
    nome, pagamentos = next(iter(com_pagamento.items()))
    no_cadastro = nome in universo.fornecedores.cnpj_por_nome
    return nome if no_cadastro and len(pagamentos) == 1 else None


def alternativa_b(
    pedido: dict, parecidos: Sequence[tuple[str, float]], universo: Universo
) -> str | None:
    """O mais parecido, com 85 ou mais, margem de 10 e um pagamento de data e valor."""
    if not parecidos:
        return None
    melhor, nota = parecidos[0]
    segunda = parecidos[1][1] if len(parecidos) > 1 else 0
    if nota < LIMIAR_NOME or nota - segunda < MARGEM_NOME:
        return None
    if melhor not in universo.fornecedores.cnpj_por_nome:
        return None
    if len(pagamentos_compativeis(melhor, pedido, universo)) != 1:
        return None
    return melhor


# ------------------------------------------------------------------ teste de risco


def testado_na_leitura_anterior(
    pedido: dict, resultado: dict, universo: Universo
) -> bool:
    """Nome exato, `status_busca` "unico" e pedido de dia exato com valor."""
    return (
        resultado["resolucao_fornecedor"] == "exato"
        and resultado["status_busca"] == "unico"
        and pedido["data_mencionada_min"] is not None
        and pedido["data_mencionada_min"] == pedido["data_mencionada_max"]
        and pedido["valor_mencionado_min"] is not None
    )


def testado_na_leitura_nova(pedido: dict, resultado: dict, universo: Universo) -> bool:
    """Nome exato (não folha), com data e valor, e um único pagamento com os dois."""
    if resultado["resolucao_fornecedor"] != "exato":
        return False
    if pedido["data_mencionada_min"] is None or pedido["valor_mencionado_min"] is None:
        return False
    nome = chave_do_nome(pedido["fornecedor_mencionado"])
    return len(pagamentos_compativeis(nome, pedido, universo)) == 1


LEITURAS: dict[str, Callable[[dict, dict, Universo], bool]] = {
    "anterior": testado_na_leitura_anterior,
    "nova": testado_na_leitura_nova,
}


def risco_do_pedido(pedido: dict, cnpj: str, universo: Universo) -> dict[str, int]:
    """Sem o fornecedor certo: há vizinho? Quem escolheria um pagamento (errado)?"""
    sem = sem_o_fornecedor(universo, cnpj)
    nome = chave_do_nome(pedido["fornecedor_mencionado"])
    parecidos = parecidos_com(nome, sem.fornecedores)
    if not parecidos or parecidos[0][1] < LIMIAR_NOME:
        return {}
    com_a = buscar(pedido, sem.fornecedores, sem.indice)
    antes = buscar(pedido, sem.fornecedores, sem.indice, alternativa_a=False)
    return {
        "com_vizinho": 1,
        "erros_a": int(alternativa_a(pedido, parecidos, sem) is not None),
        "erros_b": int(alternativa_b(pedido, parecidos, sem) is not None),
        "erros_busca": int(com_a["status_busca"] == "unico"),
        "erros_antes": int(antes["status_busca"] == "unico"),
    }


def medir(
    pedidos: Sequence[dict], comprovantes: Sequence[dict], cadastros: Cadastros
) -> dict[str, int]:
    """Só contagens. `pedidos` já vem sem os do gabarito."""
    universo = montar_universo(cadastros, comprovantes)
    f = universo.fornecedores
    obtido: Counter = Counter()
    for pedido in pedidos:
        com_a = buscar(pedido, f, universo.indice)
        antes = buscar(pedido, f, universo.indice, alternativa_a=False)
        nome = chave_do_nome(pedido["fornecedor_mencionado"])

        if antes["resolucao_fornecedor"] == "ambiguo":
            obtido["ambiguos"] += 1
            obtido["ambiguos_um_pagamento"] += antes["n_candidatos"] == 1
            obtido["resolvidos_a_busca"] += FLAG_POR_DATA_E_VALOR in com_a["flags"]
            if not pedido["menciona_folha"]:
                parecidos = parecidos_com(nome, f)
                obtido["resolvidos_a"] += (
                    alternativa_a(pedido, parecidos, universo) is not None
                )
                obtido["resolvidos_b"] += (
                    alternativa_b(pedido, parecidos, universo) is not None
                )

        for leitura, testado in LEITURAS.items():
            # A leitura "anterior" é definida pela regra de antes; a "nova", pelo nome.
            if testado(pedido, antes, universo):
                obtido[f"risco_{leitura}_pedidos"] += 1
                risco = risco_do_pedido(pedido, antes["fornecedor_cnpj"], universo)
                for medida, valor in risco.items():
                    obtido[f"risco_{leitura}_{medida}"] += valor

    chaves = [
        *ESPERADO,
        *(f"risco_{leitura}_{m}" for leitura in LEITURAS for m in MEDIDAS_DO_RISCO),
    ]
    return {chave: int(obtido[chave]) for chave in dict.fromkeys(chaves)}


# ------------------------------------------------------------------ saída


def imprimir(obtido: dict[str, int], total_de_pedidos: int) -> bool:
    """Imprime só agregados; devolve se todas as contagens esperadas batem."""
    print(f"D-021, pedidos sem gabarito ({total_de_pedidos}): só contagens")
    print("\nContagens com valor esperado (D-021 e a trava da adoção da A):")
    batem = True
    for chave, esperado in ESPERADO.items():
        diferenca = obtido[chave] - esperado
        batem &= diferenca == 0
        print(
            f"  {ROTULOS[chave]:<58} obtido {obtido[chave]:>5}"
            f" | esperado {esperado:>5} | diferença {diferenca:+d}"
        )
    print("\nTeste de risco nas duas leituras (pagamentos errados escolhidos):")
    print(
        f"  {'leitura':<9} {'testados':>8} {'c/ vizinho':>10} {'A':>4} {'B':>4}"
        f" {'busca real':>11} {'regra de antes (info)':>22}"
    )
    for leitura in LEITURAS:
        v = [obtido[f"risco_{leitura}_{m}"] for m in MEDIDAS_DO_RISCO]
        print(
            f"  {leitura:<9} {v[0]:>8} {v[1]:>10} {v[2]:>4} {v[3]:>4}"
            f" {v[4]:>11} {v[5]:>22}"
        )
    if batem:
        print("\nresultado: reproduz (as contagens esperadas saíram iguais)")
    else:
        print(
            "\nresultado: remedido (há diferença em relação ao esperado; "
            "nenhum documento foi alterado)"
        )
    return batem


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    excluidos = ids_do_gabarito(args.base)  # só os ids; as respostas não são lidas
    pedidos = [
        p
        for p in ler_parquet(args.dados / "pedidos.parquet", COLUNAS_DO_PEDIDO)
        if p["id_pedido"] not in excluidos
    ]
    comprovantes = ler_parquet(
        args.dados / "comprovantes.parquet", COLUNAS_DO_COMPROVANTE
    )
    obtido = medir(pedidos, comprovantes, ler_cadastros(args.base))
    sys.exit(0 if imprimir(obtido, len(pedidos)) else 1)


if __name__ == "__main__":
    main()
