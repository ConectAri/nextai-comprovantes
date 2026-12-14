"""Leitura dos pedidos (CSV, Slack e e-mail) e extração de campos."""

from nextai.pedidos.tabela import (
    anexar_gabarito,
    gravar_parquet,
    montar_tabela,
    resumir,
)

__all__ = ["anexar_gabarito", "gravar_parquet", "montar_tabela", "resumir"]
