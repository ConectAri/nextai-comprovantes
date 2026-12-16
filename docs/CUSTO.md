# Estimativa de custo

Quanto custou fazer este exercício e o que custaria operar o agente em produção. Para rodar o projeto, veja o [README](../README.md); para o desenho, a [ARQUITETURA](ARQUITETURA.md). As decisões citadas como D-xxx estão em [DECISOES.md](DECISOES.md).

**Regra deste documento:** só entram valores informados pelo autor ou medidos no repositório, cada um com a origem. Preço de plano ou de API **não** é citado de memória: onde faltaria um preço, o documento dá a fórmula e diz o que precisa ser medido.

## 1. Gasto no exercício

| Item | Custo | Origem |
|---|---|---|
| APIs de LLM | **R$ 0,00** | O pipeline não usa API (seção 1.1). |
| Claude Pro (chat/Projeto e Claude Code) | **R$ 110,00** | Assinatura mensal contratada em 14/12/2026; valor informado pelo autor, sem impostos (não consultado em tabela de preços). |
| GitHub (repositório público) | R$ 0,00 | Informado pelo autor. |
| Python e bibliotecas (pandas, pyarrow, lxml, openpyxl, rapidfuzz, pytest, ruff) | R$ 0,00 | Pacotes livres, listados em `requirements.txt`. |
| Gamma (ferramenta de design com IA), plano gratuito | R$ 0,00 | Informado pelo autor. Usada só para gerar a imagem `docs/img/fluxo-agente.png` do README; o agente entregue não a chama. |
| Tempo de máquina | cerca de 2 minutos por execução completa, com a instalação das dependências | Medido em duas execuções numa cópia limpa, na máquina do autor ([README](../README.md#4-rodar-o-pipeline)). |

O Claude Pro foi usado no chat (Projeto) e no Claude Code, ferramenta com que o código e os documentos foram desenvolvidos ([REGISTRO_IA.md](REGISTRO_IA.md)). A assinatura é uma ferramenta de **desenvolvimento**: o agente entregue não a chama.

Os desenhos do README (`docs/img/banner.svg` e `docs/img/evolucao.svg`) e a apresentação foram feitos no chat do Claude Pro, já contado acima; a apresentação fica fora do repositório.

### 1.1 Como se prova que o pipeline não usa API

Dois comandos, a partir da raiz do repositório. O primeiro procura SDK de LLM ou de rede; o segundo, chave, token ou variável de ambiente. Nos dois, **nenhuma linha** é encontrada (o `grep` termina com código 1):

```bash
grep -rniE "anthropic|openai|langchain|llama|mistral|cohere|gemini|genai|ollama|litellm|transformers|torch|requests|httpx|urllib|aiohttp|socket|dotenv" src scripts requirements.txt pyproject.toml
grep -rniE "environ|getenv|dotenv|api_key|apikey|secret|token" src scripts requirements.txt pyproject.toml
```

Para ver tudo o que `src/` importa (só biblioteca padrão e cinco pacotes de dados):

```bash
grep -rhoE "^(import|from) [a-zA-Z_0-9.]+" src | awk '{print $2}' | cut -d. -f1 | sort -u
```

Os pacotes que não são da biblioteca padrão e não são `nextai` são: `pandas`, `pyarrow`, `lxml`, `openpyxl` e `rapidfuzz`. O código não faz chamada de rede nem de modelo de linguagem: a primeira busca acima não acha biblioteca de rede nem SDK. Os outros dois pacotes de `requirements.txt` (`pytest` e `ruff`) são de desenvolvimento e não são importados por `src/`. O repositório não traz `.env` nem `.env.example`, porque o pipeline não lê variável de ambiente (segunda busca acima).

Isso decorre das decisões [D-007](DECISOES.md) e [D-009](DECISOES.md): o pipeline é determinístico, e LLM ou ML só entrariam como apoio, com ganho e custo medidos. Como as regras bastaram para o gabarito, **nenhum apoio foi implementado**.

## 2. Projeção para produção

Tudo nesta seção é **hipótese**: nada foi medido em produção.

### 2.1 Cenário do pipeline atual, sem LLM (hipótese)

- **Não há custo variável por pedido de LLM ou de API**, porque o pipeline não chama nenhum serviço externo.
- Os custos que sobram são dois, e **nenhum foi medido em produção**:
  1. a **execução em lote**, que consome CPU. A única medida disponível é a do exercício: cerca de 2 minutos, com a instalação das dependências, para os 150.000 comprovantes e os 8.000 pedidos, numa máquina do autor ([README](../README.md#4-rodar-o-pipeline)). Ela não permite estimar um valor em reais nem um tempo em outro ambiente;
  2. a **revisão humana dos rascunhos** pelo time financeiro. A [ARQUITETURA](ARQUITETURA.md#7-pontos-de-intervenção-humana) recomenda essa revisão, ao menos para os `enviar`, porque o remetente do pedido não é autenticado ([D-015](DECISOES.md)). O tempo por rascunho não foi medido.

### 2.2 Cenário opcional, não implementado: LLM só como apoio de extração (hipótese)

Este cenário **não existe no código**. Descreve só como seria o custo se, no futuro, um LLM lesse os pedidos que as regras não conseguem ler (os que hoje ficam sem campo e caem em `pedir_informacao`; veja [qualidade_dados.md](qualidade_dados.md), seção 9.5). A decisão final continuaria sendo das regras ([D-009](DECISOES.md)): o modelo só devolveria campos (fornecedor, data, valor) para a busca.

A fórmula do custo por pedido, com preços **do contrato vigente** (não informados aqui):

```
custo por pedido = (tokens de entrada × preço de entrada por milhão de tokens
                  + tokens de saída   × preço de saída   por milhão de tokens) ÷ 1.000.000

custo mensal = custo por pedido × pedidos por mês que caem no resíduo
```

O que precisa ser **medido antes** de qualquer número:

| O que medir | Como |
|---|---|
| Quantos pedidos caem no resíduo | Contar, em amostra de pedidos reais, os que terminam sem campo extraído por redação não prevista (a coluna `defeitos` de `pedidos.parquet` marca o que a extração não leu). |
| Quantos tokens cada um usa, na entrada e na saída | Registrar a contagem de tokens de cada chamada de teste, com o texto já mascarado (seção 3). |
| Preço de entrada e de saída do modelo escolhido | Consultar a tabela do fornecedor no momento da contratação. |
| Ganho de acerto | Comparar as ações com e sem o apoio, no gabarito, e contar os envios indevidos (tem de ser 0). |

**Não há valores em reais de API neste documento**, de propósito: nenhum preço foi medido nem informado.

### 2.3 O que só existiria em produção real e não foi custeado

- **Fila do financeiro**: hoje o agente entrega decisões e rascunhos em lote; não há fila, acompanhamento nem leitura da resposta a uma pergunta ([ARQUITETURA](ARQUITETURA.md#7-pontos-de-intervenção-humana)).
- **Autenticação do remetente**: o e-mail ou o id do Slack do pedido são tomados como verdadeiros ([D-015](DECISOES.md)). Em produção seria preciso verificá-los.
- **Trilha de auditoria**: o `predicoes.csv` traz a `justificativa` de cada decisão, mas não há registro de quem revisou ou enviou cada resposta.
- **Envio das mensagens**: o agente não manda e-mail nem Slack e não anexa o comprovante.
- **Hospedagem, monitoramento e manutenção** do serviço, e a revisão de regras quando a política mudar.

## 3. Otimização em produção

Medidas possíveis, nenhuma implementada nem medida.

**Para o pipeline atual:**

- **Processamento incremental.** Processar só os pedidos e comprovantes novos, em vez de refazer os 150.000 registros e os 8.000 pedidos. A etapa mais demorada hoje é a leitura dos comprovantes (61 a 64 s dos cerca de 2 minutos medidos), e é a que mais se beneficia.
- **Índice por CNPJ e por protocolo.** A busca acharia o fornecedor e o pagamento sem varrer a tabela inteira.
- **Paralelismo por arquivo.** Os 175 arquivos de comprovantes são independentes entre si.
- **Cache** dos cadastros e das tabelas já processadas.

**Se um LLM for adotado (seção 2.2):**

- **Só no resíduo**: chamar o modelo apenas para o pedido que as regras não leram.
- **Modelo menor**, se o teste mostrar que ele basta para extrair campos.
- **Mascarar antes de enviar**: conta, CNPJ e nomes de pessoas não podem sair da empresa no texto do pedido.
- **Limite mensal de gasto** na conta da API e **registro de tokens** por chamada.
- **Só adotar se um teste no gabarito mostrar ganho sem nenhum envio indevido.** Um ganho de acerto não compensa um único envio a quem não tem permissão (prioridade 1 do projeto).

## 4. Limites

- **Nada foi medido em produção.** Os únicos números deste documento são o tempo de uma execução do exercício e o valor da assinatura informado pelo autor.
- **A revisão humana não está custeada**, nem o tempo de quem a faria.
- **Não há valores de API.** Nenhum preço de LLM foi usado, porque o exercício não gastou nada com API e nenhum preço foi informado ou medido.
- **A estimativa de horas fica fora do repositório.** Está na apresentação, com as suas premissas. Este repositório não afirma horas economizadas nem retorno financeiro ([README](../README.md#o-que-ficou-fora-de-escopo)).
