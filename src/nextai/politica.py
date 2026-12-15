"""As regras da política de atendimento. Funções puras: não leem nem gravam nada.

A regra 4 (dados bancários) está em `mascaramento.py`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from nextai.cadastros import Cadastros, CentroDeCusto

ENVIAR, PEDIR, ESCALAR = "enviar", "pedir_informacao", "escalar"

CENTRO_DA_FOLHA = "CC-RH-02"  # regra 1
NOTA_DO_NOME_APROXIMADO = "Nome do fornecedor aproximado e confirmado por data e valor."
AREAS_DA_FOLHA = frozenset({"RH", "Finanças"})
AREA_DO_FINANCEIRO = "Finanças"  # só é solicitante na folha (D-025)
# Marcas do parser de um CNPJ que não veio escrito corretamente (D-011).
DEFEITOS_DE_CNPJ = frozenset(
    {
        "cnpj_vazio",
        "cnpj_incompleto",
        "cnpj_com_espaco",
        "cnpj_com_letra_o",
        "cnpj_formato_diferente",
    }
)


@dataclass(frozen=True)
class Veredito:
    acao: str
    regra: str  # regra_1 a regra_6
    justificativa: str  # sem dado pessoal
    falta: str | None = None  # o que perguntar, em pedir_informacao


@dataclass(frozen=True)
class Caso:
    """O que as regras precisam saber de um pedido."""

    area: str | None  # do cadastro; None: solicitante fora do cadastro
    status_busca: str
    folha: bool = False
    fornecedor_ambiguo: bool = False
    so_inelegivel: bool = False
    centro: str | None = None  # do pagamento escolhido; None: dúvida
    centro_escrito: str | None = None  # o que o registro traz, se existe no cadastro
    centros_candidatos: tuple[str | None, ...] = ()
    centro_do_fornecedor: str | None = None  # padrão do fornecedor identificado
    falta: str | None = None  # o que o pedido ainda não disse
    nome_aproximado_por_data_e_valor: bool = False  # D-021, alternativa A


Centros = dict[str, CentroDeCusto]


# ------------------------------------------------------------------ permissão


def areas_permitidas(centro: str | None, centros: Centros) -> frozenset[str]:
    """Regras 1 e 2. Centro ausente ou desconhecido: ninguém."""
    if centro not in centros:
        return frozenset()
    cadastro = centros[centro]
    if centro == CENTRO_DA_FOLHA:  # exceção à área dona
        restritas = cadastro.areas_restritas
        return AREAS_DA_FOLHA if restritas is None else AREAS_DA_FOLHA & restritas
    dona = frozenset({cadastro.area_dona}) - {""}
    if cadastro.areas_restritas is None:
        return dona
    return dona & cadastro.areas_restritas  # restrito só tira acesso (D-024)


def pode_receber(area: str | None, centro: str | None, centros: Centros) -> bool:
    return area is not None and area in areas_permitidas(centro, centros)


def cnpj_exato(registro: dict) -> bool:
    """Escrito corretamente na origem: CNPJ corrigido não conta (D-011)."""
    defeitos = set(registro["defeitos"] or ())
    return bool(registro["cnpj"]) and not DEFEITOS_DE_CNPJ & defeitos


def centro_do_pagamento(
    registro: dict,
    copias: Sequence[dict],
    cadastros: Cadastros,
    cnpj_identificado: str | None = None,
) -> str | None:
    """O centro de custo que decide a permissão. None quando há dúvida.

    Vale o do registro. Ausente ou inexistente: o padrão do fornecedor, só com CNPJ
    exato (D-011, D-012). Outra cópia com um centro diferente: dúvida. Pagamento do
    fornecedor da folha conta como folha (D-029).
    """
    centro = registro["centro_custo"]
    if centro not in cadastros.centros:
        exato = cnpj_exato(registro)
        padrao = cadastros.centro_padrao_por_cnpj
        centro = padrao.get(registro["cnpj"]) if exato else None
    if centro not in cadastros.centros:
        return None
    das_copias = {c["centro_custo"] for c in copias} & set(cadastros.centros)
    if not das_copias <= {centro}:
        return None
    # Só restringe: quem já estava em dúvida continua em dúvida.
    padrao = cadastros.centro_padrao_por_cnpj
    donos = registro["cnpj"], cnpj_identificado
    if any(padrao.get(cnpj) == CENTRO_DA_FOLHA for cnpj in donos):
        return CENTRO_DA_FOLHA
    return centro


def com_nota_do_nome(veredito: Veredito, caso: Caso) -> Veredito:
    """Diz na justificativa que o nome do pedido foi aproximado (D-021, A).

    Só acrescenta no fim: o prefixo "Regra N:" e a ação não mudam.
    """
    if not caso.nome_aproximado_por_data_e_valor:
        return veredito
    nota = f"{veredito.justificativa} {NOTA_DO_NOME_APROXIMADO}"
    return replace(veredito, justificativa=nota)


def _negar(area: str | None, centro: str | None, centros: Centros) -> Veredito:
    if centro not in centros:
        motivo = "centro de custo ausente ou desconhecido; não há como checar"
        return Veredito(ESCALAR, "regra_2", f"Regra 2: {motivo} a permissão.")
    if centro == CENTRO_DA_FOLHA:
        return Veredito(
            ESCALAR,
            "regra_1",
            f"Regra 1: folha só vai para RH ou Finanças; o solicitante é de {area}.",
        )
    return Veredito(
        ESCALAR,
        "regra_2",
        f"Regra 2: o centro de custo {centro} pertence a "
        f"{centros[centro].area_dona}; o solicitante é de {area}.",
    )


# ------------------------------------------------------------------ regras
# Cada uma devolve um Veredito quando decide o caso, e None quando não se aplica.


def solicitante_fora_do_cadastro(caso: Caso, centros: Centros) -> Veredito | None:
    """Quem não está no cadastro não pode receber nada: nem vale perguntar."""
    if caso.area is not None:
        return None
    return Veredito(
        ESCALAR,
        "regra_2",
        "Regra 2: solicitante fora do cadastro; não há como checar a permissão.",
    )


def pedido_de_folha(caso: Caso) -> bool:
    """O pedido fala em folha, ou o pagamento (todos os candidatos) é da folha."""
    candidatos = caso.centros_candidatos
    so_candidatos_da_folha = bool(candidatos) and set(candidatos) == {CENTRO_DA_FOLHA}
    return caso.folha or caso.centro == CENTRO_DA_FOLHA or so_candidatos_da_folha


def financas_so_na_folha(caso: Caso, centros: Centros) -> Veredito | None:
    """Política, observações: "O time financeiro não é solicitante neste exercício,
    exceto no caso da folha (regra 1)." Lido literalmente (D-025).
    """
    if caso.area != AREA_DO_FINANCEIRO or pedido_de_folha(caso):
        return None
    return Veredito(
        ESCALAR,
        "observacao_financeiro",
        "Política, observações: o time financeiro só é solicitante na folha (regra 1).",
    )


def permissao_antes_de_perguntar(caso: Caso, centros: Centros) -> Veredito | None:
    """Ordem alternativa (D-005): sem permissão no fornecedor, escala sem perguntar."""
    centro = caso.centro_do_fornecedor
    if caso.status_busca != "sem_informacao_minima" or centro not in centros:
        return None
    if pode_receber(caso.area, centro, centros):
        return None
    return _negar(caso.area, centro, centros)


def regra_6_informacao_minima(caso: Caso, centros: Centros) -> Veredito | None:
    if caso.status_busca != "sem_informacao_minima":
        return None
    if caso.folha and caso.area not in AREAS_DA_FOLHA:
        return Veredito(
            ESCALAR,
            "regra_1",
            "Regra 1: folha só vai para RH ou Finanças; não há o que perguntar.",
        )
    return Veredito(
        PEDIR,
        "regra_6",
        f"Regra 6: o pedido não identifica o pagamento; pedir {caso.falta}.",
        caso.falta,
    )


def regra_5_sem_comprovante(caso: Caso, centros: Centros) -> Veredito | None:
    if caso.status_busca != "nenhum":
        return None
    motivo = "nenhum comprovante corresponde ao pedido"
    if caso.so_inelegivel:
        motivo = "o registro possível está sem protocolo, incompleto ou inválido"
    return Veredito(ESCALAR, "regra_5", f"Regra 5: {motivo}.")


def regra_3_mais_de_um_pagamento(caso: Caso, centros: Centros) -> Veredito | None:
    if caso.status_busca != "multiplos":
        return None
    candidatos = caso.centros_candidatos
    if not candidatos:
        return Veredito(
            ESCALAR, "regra_5", "Regra 5: nenhum pagamento possível tem protocolo."
        )
    if not any(pode_receber(caso.area, c, centros) for c in candidatos):
        folha = all(c == CENTRO_DA_FOLHA for c in candidatos)
        numero = 1 if folha else 2
        motivo = "o solicitante não tem permissão para nenhum pagamento possível"
        return Veredito(ESCALAR, f"regra_{numero}", f"Regra {numero}: {motivo}.")
    if caso.fornecedor_ambiguo:
        falta = "a razão social completa ou o CNPJ do fornecedor"
        motivo = "o nome corresponde a mais de um fornecedor"
    elif caso.falta:
        falta, motivo = caso.falta, "há mais de um pagamento possível"
    else:
        return Veredito(
            ESCALAR,
            "regra_3",
            "Regra 3: mais de um pagamento com a mesma data e o mesmo valor.",
        )
    return Veredito(PEDIR, "regra_3", f"Regra 3: {motivo}; pedir {falta}.", falta)


def centro_difere_do_padrao(caso: Caso, centros: Centros) -> Veredito | None:
    """Pagamento único com centro escrito diferente do padrão do fornecedor: dúvida.

    Sem isto, um pagamento com o centro errado iria para a área errada (D-029).
    """
    if caso.status_busca != "unico" or caso.centro_escrito is None:
        return None
    if caso.centro_escrito == caso.centro_do_fornecedor:
        return None
    return Veredito(
        ESCALAR,
        "regra_2",
        "Regra 2: o centro de custo do pagamento difere do padrão do fornecedor; "
        "não há como confirmar a permissão.",
    )


def permissao_e_envio(caso: Caso, centros: Centros) -> Veredito | None:
    """Pagamento único: só envia se passar pelas regras 1 e 2."""
    if caso.status_busca != "unico":
        return None
    if not pode_receber(caso.area, caso.centro, centros):
        return _negar(caso.area, caso.centro, centros)
    if caso.centro == CENTRO_DA_FOLHA:
        return Veredito(
            ENVIAR,
            "regra_1",
            f"Regra 1: folha; o solicitante é de {caso.area}, área autorizada.",
        )
    return Veredito(
        ENVIAR,
        "regra_2",
        "Regra 2: pagamento único; o solicitante é da área dona do centro de custo "
        f"{caso.centro}.",
    )


def falta_no_pedido(pedido: dict, *, sem_minimo: bool, fornecedor_certo: bool) -> str:
    """O que perguntar. Vazio quando o pedido já traz data e valor exatos."""
    if sem_minimo:
        dados = "a data ou o valor do pagamento"
        if fornecedor_certo:
            return dados
        return f"a razão social ou o CNPJ do fornecedor e {dados}"
    inicio, fim = pedido["data_mencionada_min"], pedido["data_mencionada_max"]
    minimo, maximo = pedido["valor_mencionado_min"], pedido["valor_mencionado_max"]
    dia = inicio is not None and inicio == fim
    valor = minimo is not None and minimo == maximo
    if dia and valor:
        return ""
    if dia:
        return "o valor exato do pagamento"
    if valor:
        return "a data do pagamento"
    return "a data exata ou o valor do pagamento"
