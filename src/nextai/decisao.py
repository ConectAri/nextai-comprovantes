"""Decide a ação de cada pedido e redige a resposta.

Junta a busca, os pedidos, os comprovantes e os cadastros, e aplica as regras na
ordem escolhida. Não lê o gabarito nem as colunas bancárias.

Uso: PYTHONPATH=src python -m nextai.decisao [--ordem base|permissao_antes]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from nextai import politica as regras
from nextai.busca import (
    COLUNAS_DO_COMPROVANTE,
    FLAG_POR_DATA_E_VALOR,
    Pagamento,
    agrupar_pagamentos,
    ler_parquet,
)
from nextai.cadastros import Cadastros, Solicitante, ler_cadastros, ler_solicitantes
from nextai.mascaramento import (
    RESPOSTA_DE_ESCALADA,
    reprovar,
    resposta_de_envio,
    resposta_de_pergunta,
)
from nextai.pedidos.comum import PedidoBruto
from nextai.pedidos.solicitante import identificar

# Nomes do predicoes.csv (D-001): mudar a grafia é mudar só esta linha.
COLUNAS = (
    "id_pedido",
    "acao",
    "protocolo",
    "arquivo",
    "justificativa",
    "resposta_rascunho",
)
ID, ACAO, PROTOCOLO, ARQUIVO, JUSTIFICATIVA, RESPOSTA = COLUNAS

Regra = Callable[[regras.Caso, regras.Centros], regras.Veredito | None]
# Quem não pode ser solicitante sai antes de qualquer pergunta, nas duas ordens.
BARRADOS: tuple[Regra, ...] = (
    regras.solicitante_fora_do_cadastro,
    regras.financas_so_na_folha,
)
POR_STATUS: tuple[Regra, ...] = (
    regras.regra_6_informacao_minima,
    regras.regra_5_sem_comprovante,
    regras.regra_3_mais_de_um_pagamento,
    regras.centro_difere_do_padrao,  # antes do único caminho que envia
    regras.permissao_e_envio,
)
ORDENS = {
    "base": (*BARRADOS, *POR_STATUS),
    "permissao_antes": (*BARRADOS, regras.permissao_antes_de_perguntar, *POR_STATUS),
}

COLUNAS_DO_PEDIDO = (
    "id_pedido",
    "origem",
    "data_hora",
    "solicitante_nome",
    "solicitante_email",
    "solicitante_id_slack",
    "data_mencionada_min",
    "data_mencionada_max",
    "valor_mencionado_min",
    "valor_mencionado_max",
    "menciona_folha",
)
COLUNAS_DA_BUSCA = (
    "id_pedido",
    "status_busca",
    "resolucao_fornecedor",
    "fornecedor_cnpj",
    "protocolos_candidatos",
    "protocolo",
    "arquivo",
    "aba",
    "linha",
    "flags",
)
ESQUEMA = pa.schema(
    [
        *((coluna, pa.string()) for coluna in COLUNAS),
        ("regra_aplicada", pa.string()),
        ("status_busca", pa.string()),
        ("flags", pa.list_(pa.string())),
        # Uso interno: o que a busca identificou, mesmo quando não se envia.
        ("protocolo_identificado", pa.string()),
        ("arquivo_identificado", pa.string()),
        ("protocolos_candidatos", pa.list_(pa.string())),
    ]
)


def decidir(caso: regras.Caso, centros: regras.Centros, ordem: str = "base"):
    """A primeira regra da ordem que se aplica decide. Nenhuma: escala."""
    for regra in ORDENS[ordem]:
        if veredito := regra(caso, centros):
            return regras.com_nota_do_nome(veredito, caso)
    return regras.com_nota_do_nome(
        regras.Veredito(
            regras.ESCALAR, "regra_5", "Regra 5: situação não prevista; conferir."
        ),
        caso,
    )


def area_do_solicitante(
    pedido: dict, solicitantes: Sequence[Solicitante]
) -> str | None:
    """Sempre do cadastro (D-015); a área escrita no pedido nem é lida."""
    bruto = PedidoBruto(
        pedido["id_pedido"],
        pedido["origem"],
        pedido["data_hora"],
        texto="",
        corpo="",
        nome=pedido["solicitante_nome"],
        email=pedido["solicitante_email"],
        id_slack=pedido["solicitante_id_slack"],
    )
    solicitante, _ = identificar(bruto, solicitantes)
    return solicitante.area if solicitante else None


def _escolhido(achado: dict, pagamento: Pagamento | None) -> dict | None:
    """O registro que a busca escolheu, se ainda está na tabela."""
    origem = achado["arquivo"], achado["aba"], achado["linha"]
    registros = pagamento.registros if pagamento else ()
    return next(
        (r for r in registros if (r["arquivo"], r["aba"], r["linha"]) == origem),
        None,
    )


def montar_caso(
    pedido: dict,
    achado: dict,
    area: str | None,
    pagamentos: dict[str, Pagamento],
    cadastros: Cadastros,
) -> regras.Caso:
    status = achado["status_busca"]
    identificado = achado["fornecedor_cnpj"]
    candidatos = tuple(
        regras.centro_do_pagamento(
            p.escolhido() or p.registros[0], p.registros, cadastros, identificado
        )
        for p in map(pagamentos.get, achado["protocolos_candidatos"])
        if p
    )
    centro = None
    pagamento = pagamentos.get(achado["protocolo"])
    registro = _escolhido(achado, pagamento)
    fornecedor = cadastros.nome_por_cnpj.get(achado["fornecedor_cnpj"])
    # Sem registro, data, valor ou razão social não há o que enviar: fica em dúvida.
    if registro and fornecedor and pagamento.data and pagamento.valor is not None:
        centro = regras.centro_do_pagamento(
            registro, pagamento.registros, cadastros, identificado
        )
    escrito = registro["centro_custo"] if registro else None
    certo = achado["resolucao_fornecedor"] in ("exato", "aproximado", "folha")
    return regras.Caso(
        area=area,
        status_busca=status,
        folha=bool(pedido["menciona_folha"]),
        fornecedor_ambiguo="fornecedor_ambiguo" in achado["flags"],
        nome_aproximado_por_data_e_valor=FLAG_POR_DATA_E_VALOR in achado["flags"],
        so_inelegivel="so_candidato_inelegivel" in achado["flags"],
        centro=centro,
        centro_escrito=escrito if escrito in cadastros.centros else None,
        centros_candidatos=candidatos,
        centro_do_fornecedor=cadastros.centro_padrao_por_cnpj.get(
            achado["fornecedor_cnpj"]
        ),
        falta=regras.falta_no_pedido(
            pedido,
            sem_minimo=status == "sem_informacao_minima",
            fornecedor_certo=certo,
        ),
    )


def redigir(
    veredito: regras.Veredito,
    achado: dict,
    pagamentos: dict[str, Pagamento],
    cadastros: Cadastros,
) -> tuple[regras.Veredito, str]:
    """A resposta, já passada pela guarda. Reprovada: escala com o texto padrão."""
    if veredito.acao == regras.ENVIAR:
        pagamento = pagamentos[achado["protocolo"]]
        resposta = resposta_de_envio(
            cadastros.nome_por_cnpj[achado["fornecedor_cnpj"]],
            pagamento.data,
            pagamento.valor,
        )
    elif veredito.acao == regras.PEDIR:
        resposta = resposta_de_pergunta(veredito.falta)
    else:
        resposta = RESPOSTA_DE_ESCALADA
    if motivo := reprovar(resposta):
        veredito = regras.Veredito(
            regras.ESCALAR,
            "regra_4",
            f"Regra 4: resposta reprovada pela guarda de segurança ({motivo}).",
        )
        resposta = RESPOSTA_DE_ESCALADA
    return veredito, resposta


def decidir_todos(
    pedidos: Iterable[dict],
    busca: Iterable[dict],
    comprovantes: Iterable[dict],
    cadastros: Cadastros,
    solicitantes: Sequence[Solicitante],
    ordem: str = "base",
) -> list[dict]:
    pagamentos = {
        p.protocolo: p for p in agrupar_pagamentos(comprovantes) if p.protocolo
    }
    achados = {a["id_pedido"]: a for a in busca}
    linhas = []
    for pedido in pedidos:
        achado = achados[pedido["id_pedido"]]
        area = area_do_solicitante(pedido, solicitantes)
        caso = montar_caso(pedido, achado, area, pagamentos, cadastros)
        veredito = decidir(caso, cadastros.centros, ordem)
        veredito, resposta = redigir(veredito, achado, pagamentos, cadastros)
        envia = veredito.acao == regras.ENVIAR
        linhas.append(
            {
                ID: pedido["id_pedido"],
                ACAO: veredito.acao,
                PROTOCOLO: achado["protocolo"] if envia else None,
                ARQUIVO: achado["arquivo"] if envia else None,
                JUSTIFICATIVA: veredito.justificativa,
                RESPOSTA: resposta,
                "regra_aplicada": veredito.regra,
                "status_busca": achado["status_busca"],
                "flags": achado["flags"],
                "protocolo_identificado": achado["protocolo"],
                "arquivo_identificado": achado["arquivo"],
                "protocolos_candidatos": achado["protocolos_candidatos"],
            }
        )
    return linhas


def resumir(linhas: Sequence[dict]) -> dict[str, object]:
    """Só agregados: pode ir para o terminal sem expor dados."""
    por_regra = Counter((x[ACAO], x["regra_aplicada"]) for x in linhas)
    return {
        "pedidos": len(linhas),
        "acao": dict(Counter(x[ACAO] for x in linhas).most_common()),
        "acao_e_regra": {f"{a} | {r}": n for (a, r), n in sorted(por_regra.items())},
    }


def gravar_parquet(linhas: Sequence[dict], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(list(linhas), schema=ESQUEMA), caminho)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, default=Path("data/raw/base_candidato"))
    parser.add_argument("--dados", type=Path, default=Path("data/processed"))
    parser.add_argument("--ordem", choices=ORDENS, default="base")
    parser.add_argument("--saida", type=Path, help="padrão: DADOS/decisoes.parquet")
    args = parser.parse_args()
    saida = args.saida or args.dados / "decisoes.parquet"

    linhas = decidir_todos(
        ler_parquet(args.dados / "pedidos.parquet", COLUNAS_DO_PEDIDO),
        ler_parquet(args.dados / "busca.parquet", COLUNAS_DA_BUSCA),
        ler_parquet(args.dados / "comprovantes.parquet", COLUNAS_DO_COMPROVANTE),
        ler_cadastros(args.base),
        ler_solicitantes(args.base),
        args.ordem,
    )
    print(json.dumps(resumir(linhas), ensure_ascii=False, indent=2))
    gravar_parquet(linhas, saida)
    print(f"gravado em {saida}")


if __name__ == "__main__":
    main()
