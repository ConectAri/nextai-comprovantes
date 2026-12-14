"""Junta os três formatos em uma tabela única de comprovantes."""

from __future__ import annotations

import unicodedata
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd

from nextai.cadastros import Cadastros, ler_cadastros
from nextai.parsers import normalizacao as norm
from nextai.parsers.comum import CAMPOS, RegistroBruto
from nextai.parsers.excel import ler_excel
from nextai.parsers.txt import ler_txt
from nextai.parsers.xml import ler_xml

# Fixa, e não "hoje", para a mesma base gerar sempre a mesma tabela.
DATA_DE_REFERENCIA = date(2026, 12, 14)
LEITORES = (
    ("xml", "*.xml", ler_xml),
    ("txt", "*.txt", ler_txt),
    ("excel", "*.xlsx", ler_excel),
)
COLUNAS = (
    *CAMPOS,
    *(f"{campo}_original" for campo in CAMPOS),
    "formato",
    "layout",
    "arquivo",
    "aba",
    "linha",
    "defeitos",
    "incompleto",
    "elegivel_envio",
)


def ler_registros(base: Path) -> list[RegistroBruto]:
    registros: list[RegistroBruto] = []
    for pasta, padrao, leitor in LEITORES:
        arquivos = sorted((base / "comprovantes" / pasta).glob(padrao))
        if not arquivos:
            raise FileNotFoundError(f"nenhum arquivo {padrao} em comprovantes/{pasta}")
        for caminho in arquivos:
            registros.extend(leitor(caminho))
    return registros


def elegivel_para_envio(
    incompleto: bool, protocolo: str | None, valor: Decimal | None
) -> bool:
    """Condições do próprio registro (D-010, D-013, D-014). Não avalia permissão."""
    if incompleto or protocolo is None:
        return False
    return valor is None or valor > 0


def normalizar_registro(
    registro: RegistroBruto, cadastros: Cadastros, referencia: date
) -> dict[str, object]:
    """Uma linha da tabela, ainda sem os defeitos que comparam nomes entre registros."""
    bruto, layout = registro.campos, registro.layout
    resultados = {
        "protocolo": norm.normalizar_protocolo(bruto["protocolo"], layout),
        "data": norm.normalizar_data(bruto["data"], referencia),
        "valor": norm.normalizar_valor(bruto["valor"], layout),
        "favorecido": (norm.normalizar_nome(bruto["favorecido"]), []),
        "cnpj": norm.normalizar_cnpj(bruto["cnpj"], layout),
        "centro_custo": norm.normalizar_centro(
            bruto["centro_custo"], cadastros.centros
        ),
        "forma": norm.normalizar_forma(bruto["forma"]),
        "conta_destino": norm.normalizar_conta(bruto["conta_destino"], layout),
        "via": norm.normalizar_via(bruto["via"], registro.via_padrao),
    }
    linha: dict[str, object] = {}
    defeitos = list(registro.defeitos)
    for campo in CAMPOS:
        valor, codigos = resultados[campo]
        linha[campo] = None if campo in registro.cortados else valor
        linha[f"{campo}_original"] = norm.texto(bruto[campo]) or None
        defeitos.extend(codigos)
    cnpj = linha["cnpj"]
    if cnpj and cnpj not in cadastros.nome_por_cnpj:
        defeitos.append("cnpj_fora_do_cadastro")
    linha.update(
        formato=registro.formato,
        layout=layout,
        # O macOS pode guardar acentos decompostos (NFD); as saídas usam NFC.
        arquivo=unicodedata.normalize("NFC", registro.arquivo),
        aba=registro.aba,
        linha=registro.linha,
        defeitos=defeitos,
        incompleto=registro.incompleto,
        elegivel_envio=elegivel_para_envio(
            registro.incompleto, linha["protocolo"], linha["valor"]
        ),
    )
    return linha


def montar_tabela(base: Path, referencia: date = DATA_DE_REFERENCIA) -> pd.DataFrame:
    cadastros = ler_cadastros(base)
    registros = ler_registros(base)
    linhas = [normalizar_registro(r, cadastros, referencia) for r in registros]

    nomes = norm.nomes_de_referencia(
        ((x["cnpj"], x["favorecido"]) for x in linhas), cadastros.nome_por_cnpj
    )
    conhecidos = set(nomes.values())
    for registro, linha in zip(registros, linhas):
        linha["defeitos"] += norm.defeitos_do_nome(
            registro.campos["favorecido"],
            linha["cnpj"],
            nomes,
            conhecidos,
            registro.layout,
        )

    tabela = pd.DataFrame(linhas, columns=list(COLUNAS), dtype=object)
    return tabela.astype({"linha": int, "incompleto": bool, "elegivel_envio": bool})


def resumir(tabela: pd.DataFrame) -> dict[str, object]:
    """Só agregados: pode ir para o terminal sem expor dados."""
    defeitos = Counter(codigo for lista in tabela["defeitos"] for codigo in lista)
    return {
        "registros": len(tabela),
        "por_formato": tabela["formato"].value_counts().to_dict(),
        "incompletos": int(tabela["incompleto"].sum()),
        "elegiveis_para_envio": int(tabela["elegivel_envio"].sum()),
        "defeitos": dict(sorted(defeitos.items())),
    }


def gravar_parquet(tabela: pd.DataFrame, caminho: Path) -> None:
    """Esquema explícito para os tipos não dependerem do conteúdo."""
    import pyarrow as pa  # só é necessário para gravar
    import pyarrow.parquet as pq

    tipos = {
        "data": pa.date32(),
        "valor": pa.decimal128(14, 2),
        "via": pa.int8(),
        "linha": pa.int32(),
        "defeitos": pa.list_(pa.string()),
        "incompleto": pa.bool_(),
        "elegivel_envio": pa.bool_(),
    }
    esquema = pa.schema([(c, tipos.get(c, pa.string())) for c in COLUNAS])
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.Table.from_pandas(tabela, schema=esquema, preserve_index=False), caminho
    )
