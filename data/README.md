# data/

Esta pasta é a **entrada** do pipeline e guarda as suas saídas intermediárias. **Nada dela vai para o Git**, exceto este arquivo (veja o `.gitignore`), porque a base é tratada como sensível.

- `raw/base_candidato/`: a base fictícia entregue pelo case (o conteúdo do `base_candidato.zip`). Quem for rodar o projeto copia a base para cá; o passo a passo e a figura da estrutura estão no [README, seção 3](../README.md#3-colocar-a-base). Para usar outra pasta, passe `--base CAMINHO` a qualquer comando.
- `processed/`: criada pelo pipeline (`comprovantes.parquet`, `pedidos.parquet`, `busca.parquet` e `decisoes.parquet`). Tem conta de destino completa e dados dos pedidos: nunca publique.
