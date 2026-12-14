"""Junta as três origens em uma tabela única de pedidos."""

from __future__ import annotations

import csv
import re
from collections import Counter
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from pathlib import Path

import pandas as pd

from nextai.cadastros import Solicitante, ler_cadastros, ler_solicitantes
from nextai.parsers.normalizacao import normalizar_nome
from nextai.pedidos.comum import PedidoBruto
from nextai.pedidos.extracao import MESES, extrair
from nextai.pedidos.leitor_csv import ler_csv
from nextai.pedidos.leitor_eml import ler_eml
from nextai.pedidos.leitor_slack import ler_slack
from nextai.pedidos.solicitante import area_declarada_no_texto, identificar

COLUNAS = (
    "id_pedido",
    "origem",
    "data_hora",
    "texto",
    "solicitante_nome",
    "solicitante_email",
    "solicitante_id_slack",
    "area_cadastro",
    "area_declarada",
    "area_divergente",
    "fornecedor_mencionado",
    "fornecedor_mencionado_original",
    "data_mencionada",
    "data_mencionada_min",
    "data_mencionada_max",
    "data_mencionada_tipo",
    "data_mencionada_original",
    "valor_mencionado",
    "valor_mencionado_min",
    "valor_mencionado_max",
    "valor_mencionado_original",
    "forma_pagamento_mencionada",
    "forma_pagamento_mencionada_original",
    "menciona_folha",
    "defeitos",
)
CAMPOS_DO_GABARITO = ("acao", "protocolo", "arquivo", "motivo")

# Detectores soltos, mais amplos que o extrator: servem só para medir o que escapou.
INDICIOS = {
    "data": rf"\d[/-]\d|\b(?:ontem|hoje|semana|{'|'.join(MESES)})\b",
    "valor": r"R\$|\d,\d|\d\s*(?:mil|k)\b|\breais\b",
    "forma_pagamento": r"\b(?:pix|ted|doc|boleto|transfer[êe]ncia)\b",
}


def ler_pedidos(base: Path) -> list[PedidoBruto]:
    pasta = base / "pedidos"
    emails = sorted((pasta / "emails").glob("*.eml"))
    if not emails:
        raise FileNotFoundError("nenhum .eml em pedidos/emails")
    pedidos = [
        *ler_csv(pasta / "pedidos.csv"),
        *ler_slack(pasta / "slack_export.json"),
        *(ler_eml(caminho) for caminho in emails),
    ]
    repetidos = [i for i, n in Counter(p.id_pedido for p in pedidos).items() if n > 1]
    if repetidos:
        raise ValueError(f"id_pedido repetido em {len(repetidos)} casos")
    return sorted(pedidos, key=lambda p: p.id_pedido)


def montar_linha(
    pedido: PedidoBruto,
    solicitantes: Sequence[Solicitante],
    fornecedores: AbstractSet[str],
) -> dict[str, object]:
    """`fornecedores`: razões sociais do cadastro, normalizadas."""
    areas = sorted({s.area for s in solicitantes})
    solicitante, defeitos = identificar(pedido, solicitantes)
    area = solicitante.area if solicitante else None
    declarada = pedido.area_declarada or area_declarada_no_texto(pedido.corpo, areas)
    divergente = None
    if area and declarada:
        divergente = normalizar_nome(area) != normalizar_nome(declarada)
        if divergente:
            defeitos.append("area_declarada_diverge_do_cadastro")

    campos = extrair(
        pedido.corpo,
        pedido.data_hora.date(),
        frozenset(filter(None, map(normalizar_nome, areas))),
    )
    if campos.fornecedor and campos.fornecedor not in fornecedores:
        defeitos.append("fornecedor_nao_exato_no_cadastro")
    dia_exato = campos.data_min == campos.data_max
    return {
        "id_pedido": pedido.id_pedido,
        "origem": pedido.origem,
        "data_hora": pedido.data_hora,
        "texto": pedido.texto,
        "solicitante_nome": pedido.nome,
        "solicitante_email": pedido.email,
        "solicitante_id_slack": pedido.id_slack,
        "area_cadastro": area,
        "area_declarada": declarada,
        "area_divergente": divergente,
        "fornecedor_mencionado": campos.fornecedor,
        "fornecedor_mencionado_original": campos.fornecedor_original,
        # Só é preenchida quando o pedido aponta um dia; mês e faixa ficam em min/max.
        "data_mencionada": campos.data_min if dia_exato else None,
        "data_mencionada_min": campos.data_min,
        "data_mencionada_max": campos.data_max,
        "data_mencionada_tipo": campos.data_tipo,
        "data_mencionada_original": campos.data_original,
        # Valor aproximado nunca aparece como exato.
        "valor_mencionado": None if campos.valor_aproximado else campos.valor_min,
        "valor_mencionado_min": campos.valor_min,
        "valor_mencionado_max": campos.valor_max,
        "valor_mencionado_original": campos.valor_original,
        "forma_pagamento_mencionada": campos.forma,
        "forma_pagamento_mencionada_original": campos.forma_original,
        "menciona_folha": campos.menciona_folha,
        "defeitos": [*defeitos, *campos.defeitos],
    }


def montar_tabela(base: Path) -> pd.DataFrame:
    """Não recebe o gabarito: a extração não tem como depender dele."""
    solicitantes = ler_solicitantes(base)
    cadastrados = ler_cadastros(base).nome_por_cnpj.values()
    fornecedores = frozenset(filter(None, map(normalizar_nome, cadastrados)))
    linhas = [montar_linha(p, solicitantes, fornecedores) for p in ler_pedidos(base)]
    tabela = pd.DataFrame(linhas, columns=list(COLUNAS), dtype=object)
    return tabela.astype({"menciona_folha": bool})


def anexar_gabarito(tabela: pd.DataFrame, caminho: Path) -> pd.DataFrame:
    """Coluna `gabarito`, só para a avaliação; nula nos pedidos sem resposta."""
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        respostas = {
            linha["id_pedido"]: {c: linha[c] or None for c in CAMPOS_DO_GABARITO}
            for linha in csv.DictReader(arquivo)
        }
    if sobra := set(respostas) - set(tabela["id_pedido"]):
        raise ValueError(f"{len(sobra)} ids do gabarito não estão nos pedidos")
    return tabela.assign(
        gabarito=pd.Series(
            [respostas.get(i) for i in tabela["id_pedido"]],
            index=tabela.index,
            dtype=object,
        )
    )


def _taxa(extraidos: int, esperados: int) -> dict[str, object]:
    percentual = round(100 * extraidos / esperados, 2) if esperados else None
    return {"extraidos": extraidos, "de": esperados, "percentual": percentual}


def resumir(tabela: pd.DataFrame) -> dict[str, object]:
    """Só agregados: pode ir para o terminal sem expor dados."""
    tem = tabela.notna()
    indicio = {
        campo: tabela["texto"].map(
            lambda t, p=padrao: bool(re.search(p, t, re.IGNORECASE))
        )
        for campo, padrao in INDICIOS.items()
    }
    coluna_de = {
        "data": "data_mencionada_min",
        "valor": "valor_mencionado_min",
        "forma_pagamento": "forma_pagamento_mencionada",
    }
    sem_folha = ~tabela["menciona_folha"]
    taxas = {
        "fornecedor": _taxa(
            int((tem["fornecedor_mencionado"] & sem_folha).sum()), int(sem_folha.sum())
        ),
        **{
            campo: _taxa(
                int((tem[coluna] & indicio[campo]).sum()), int(indicio[campo].sum())
            )
            for campo, coluna in coluna_de.items()
        },
        "area_cadastro": _taxa(int(tem["area_cadastro"].sum()), len(tabela)),
    }
    preenchidos = {
        coluna: int(tem[coluna].sum())
        for coluna in (
            "fornecedor_mencionado",
            "data_mencionada",
            "data_mencionada_min",
            "valor_mencionado",
            "valor_mencionado_min",
            "forma_pagamento_mencionada",
        )
    }
    so_nome = (
        tem["fornecedor_mencionado"]
        & ~tem["data_mencionada_min"]
        & ~tem["valor_mencionado_min"]
    )
    return {
        "pedidos": len(tabela),
        "por_origem": tabela["origem"].value_counts().to_dict(),
        "taxa_de_extracao": taxas,
        "preenchidos": preenchidos,
        "tipos_de_data": tabela["data_mencionada_tipo"].value_counts().to_dict(),
        "mencionam_folha": int(tabela["menciona_folha"].sum()),
        "so_fornecedor_sem_data_nem_valor": int(so_nome.sum()),
        "com_area_declarada": int(tem["area_declarada"].sum()),
        "area_divergente": int(tabela["area_divergente"].eq(True).sum()),
        "defeitos": dict(
            sorted(Counter(c for lista in tabela["defeitos"] for c in lista).items())
        ),
    }


def gravar_parquet(tabela: pd.DataFrame, caminho: Path) -> None:
    import pyarrow as pa  # só é necessário para gravar
    import pyarrow.parquet as pq

    valor = pa.decimal128(14, 2)
    tipos = {
        "data_hora": pa.timestamp("us", tz="America/Sao_Paulo"),
        "data_mencionada": pa.date32(),
        "data_mencionada_min": pa.date32(),
        "data_mencionada_max": pa.date32(),
        "valor_mencionado": valor,
        "valor_mencionado_min": valor,
        "valor_mencionado_max": valor,
        "area_divergente": pa.bool_(),
        "menciona_folha": pa.bool_(),
        "defeitos": pa.list_(pa.string()),
        "gabarito": pa.struct([(c, pa.string()) for c in CAMPOS_DO_GABARITO]),
    }
    esquema = pa.schema([(c, tipos.get(c, pa.string())) for c in tabela.columns])
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.Table.from_pandas(tabela, schema=esquema, preserve_index=False), caminho
    )
