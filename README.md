<p align="center">
  <img src="docs/img/banner.svg" alt="Agente de comprovantes: Case prático Next AI. O agente lê o pedido, confere a política e decide enviar, pedir informação ou escalar." width="100%">
</p>

# Case Next AI (Grupo OLX): agente de comprovantes de pagamento

Este repositório resolve o case prático **Next AI | Banca de Gestores**, do programa de trainee em IA do Grupo OLX: um agente que atende pedidos de comprovante de pagamento escritos em texto livre. Para cada pedido, ele decide se **envia** o comprovante, **pede mais informação** ou **passa o caso ao financeiro**, e escreve a resposta, sem nunca entregar um comprovante a quem não tem permissão.

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Pipeline sem LLM](https://img.shields.io/badge/pipeline-sem%20LLM-2ea44f)
![Dados fictícios](https://img.shields.io/badge/dados-fict%C3%ADcios-6e7781)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)](LICENSE)

**De onde vem o desafio:** [Case prático Next AI — Banca de Gestores | grupo OLX](https://public-html-3cbcc7.netlify.app/#desafio), do programa de trainee Next AI do Grupo OLX. O enunciado, a política de atendimento e a base pertencem ao programa; este repositório traz apenas a resolução (código, testes e documentos).

> [!NOTE]
> **Os dados deste case são fictícios e não estão neste repositório.** A base fornecida pelo programa (comprovantes, pedidos, cadastros e gabarito de treino) deve ser colocada **só na sua máquina**, em `data/raw/base_candidato/`. A pasta `data/` é ignorada pelo Git. Veja [Dados e segurança](#dados-e-segurança).

## O case em 30 segundos

**Uma situação do dia a dia.** No financeiro de uma empresa grande, alguém pede: "me manda o comprovante do pagamento de ontem ao fornecedor X". O pedido chega por planilha, Slack ou e-mail, escrito como cada pessoa quiser, e muitas vezes sem data ou valor. Quem pede é de uma de oito áreas da empresa por exemplo, e para responder alguém precisa achar o pagamento certo entre 150.000 comprovantes e decidir se pode mandá-lo a essa pessoa.

*O que o case solicita:* Um agente que escolha, para cada pedido, uma de três ações. A política de atendimento tem 6 regras sobre quem pode receber o quê (por exemplo, o comprovante da folha de pagamento só pode ir para RH ou Finanças). O erro mais grave é enviar um comprovante a quem não tem permissão. O enunciado completo está na [página do case](https://public-html-3cbcc7.netlify.app/#desafio).

**O que este projeto faz:** Lê o pedido, entende o que foi pedido mesmo com "ontem", datas sem ano, valores aproximados e fornecedores com o nome errado, procura o pagamento certo na base, aplica as 6 regras e escreve a resposta, em português e em até 5 linhas.

| | Ação | Quando | Pedidos | % |
|:-:|---|---|--:|--:|
| 🟩 | `enviar` | O pagamento certo foi identificado e quem pediu tem permissão. A resposta cita fornecedor, data e valor | 3.880 | 49,7% |
| 🟪 | `pedir_informacao` | O pedido não basta para achar um único pagamento. A resposta diz exatamente o que falta | 1.959 | 25,1% |
| 🟧 | `escalar` | Não há comprovante, ou quem pediu não tem permissão. A resposta avisa que o financeiro vai retornar | 1.961 | 25,1% |

Essa tabela mostra a distribuição das ações no `predicoes.csv` (7.800 pedidos sem gabarito), **não o acerto**: não há gabarito para esses pedidos.

> [!IMPORTANT]
> **Na dúvida, o agente não envia.** Se o pedido é vago, ele pergunta o que falta; se não há comprovante ou quem pediu não tem permissão, passa o caso ao financeiro. As regras estão escritas em código, sem LLM na decisão, para o comportamento ser previsível e poder ser auditado ([D-007](docs/DECISOES.md)).

**O resultado, medido.**

- **Erros graves no gabarito de treino (zero):** nenhum envio indevido nem comprovante errado nos 200 pedidos, e as ações coincidem com as do gabarito em 200 de 200.
- **Violações no teste de estresse de permissão (zero):** 41.432 combinações de pedido e área, conferidas por um critério escrito à parte ([detalhes](#conferências-sem-gabarito-8000-pedidos)).

> [!WARNING]
> **Ressalva:** os 200 pedidos do gabarito foram consultados durante o desenvolvimento, e os 10 erros que sobravam (eram 190 de 200 antes) motivaram a alternativa A da [D-021](docs/DECISOES.md). Por isso o 200 de 200 **não estima o acerto nos 7.800 pedidos**. Detalhes em [Resultados medidos](#gabarito-de-treino-200-pedidos).

*Códigos como `D-021` são decisões do projeto, e "regra 5" é uma das 6 regras da política. A [legenda das referências](#legenda-das-referências) explica cada um.*

**Para onde ir agora:** [como o agente decide](#como-o-agente-decide) · [legenda dos códigos](#legenda-das-referências) · [como o projeto evoluiu](#como-o-projeto-evoluiu) · [como rodar do zero](#como-rodar-do-zero) · [gravação em vídeo](https://github.com/ConectAri/nextai-comprovantes/releases/tag/v1.0).

## Índice

- [O case em 30 segundos](#o-case-em-30-segundos)
- [O problema](#o-problema)
- [Como o agente decide](#como-o-agente-decide)
  - [Ordem das regras](#ordem-das-regras)
- [Legenda das referências](#legenda-das-referências)
  - [Decisões do projeto](#decisões-do-projeto)
  - [Regras da política](#regras-da-política)
- [Como rodar do zero](#como-rodar-do-zero)
  - [Gravação do passo a passo, em vídeo (abre a Release v1.0)](https://github.com/ConectAri/nextai-comprovantes/releases/tag/v1.0)
  - [1. Requisitos](#1-requisitos)
  - [2. Instalar](#2-instalar)
  - [3. Colocar a base](#3-colocar-a-base)
  - [4. Rodar o pipeline](#4-rodar-o-pipeline)
  - [5. Testes e estilo](#5-testes-e-estilo)
- [O que o repositório entrega](#o-que-o-repositório-entrega)
  - [Os 8 itens do case](#os-8-itens-do-case)
  - [Colunas do `predicoes.csv`](#colunas-do-predicoescsv)
- [O que foi implementado](#o-que-foi-implementado)
- [O que ficou fora de escopo](#o-que-ficou-fora-de-escopo)
- [Como o projeto evoluiu](#como-o-projeto-evoluiu)
- [Resultados medidos](#resultados-medidos)
  - [Gabarito de treino (200 pedidos)](#gabarito-de-treino-200-pedidos)
  - [Conferências sem gabarito (8.000 pedidos)](#conferências-sem-gabarito-8000-pedidos)
  - [`predicoes.csv` (7.800 pedidos sem gabarito)](#predicoescsv-7800-pedidos-sem-gabarito)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Dados e segurança](#dados-e-segurança)
- [Licença](#licença)

## O problema

Solicitantes de oito áreas pedem comprovantes de pagamento em texto livre, por CSV, Slack e e-mail, muitas vezes sem data ou valor. O agente lê o pedido e decide uma de três ações:

- `enviar`: identifica o comprovante certo e redige uma resposta curta;
- `pedir_informacao`: diz exatamente o que falta para localizar o pagamento;
- `escalar`: encaminha ao time financeiro, quando o comprovante não existe ou o solicitante não tem permissão.

A base tem 150.000 registros de comprovantes em 175 arquivos (XML, TXT e Excel, com defeitos de qualidade) e 8.000 pedidos. O erro mais grave é enviar um comprovante a quem não tem permissão; por isso, na dúvida, o agente pergunta ou escala, e nunca envia. Todas as regras estão em código, de forma determinística.

## Como o agente decide

![Fluxo de decisão do agente: pedido, leitura, busca nos comprovantes, regras da política e os três resultados (enviar, pedir informação, escalar)](docs/img/fluxo-agente.png)

*Resumo visual, em versão simplificada. Imagem gerada no Gamma a partir de um prompt do autor.*

### Ordem das regras

A primeira regra que se aplica decide ([D-005](docs/DECISOES.md)). Legenda: 🟩 enviar · 🟪 pedir informação · 🟧 escalar.

| # | O agente confere | Resultado |
|:-:|---|---|
| 1 | Quem pediu está no cadastro? | Não: 🟧 **escalar** |
| 2 | É pedido de Finanças que não seja da folha? ([D-025](docs/DECISOES.md)) | Sim: 🟧 **escalar** |
| 3 | O pedido traz data ou valor? | Não: 🟪 **pedir informação**. Exceção: pedido da folha feito por quem não é de RH nem de Finanças: 🟧 **escalar** |
| 4 | Achou algum comprovante? | Não: 🟧 **escalar** |
| 5 | Só há um pagamento possível? ([D-026](docs/DECISOES.md)) | Não: 🟪 **pedir informação**. Exceção: sem permissão para nenhum deles: 🟧 **escalar** |
| 6 | Quem pediu tem permissão, e o centro de custo do pagamento confere com o padrão do fornecedor? ([D-029](docs/DECISOES.md)) | Não: 🟧 **escalar**. Sim: 🟩 **enviar**, com a conta mascarada e sem código de barras |

A área de quem pediu vem sempre do cadastro, nunca do texto do pedido ([D-015](docs/DECISOES.md)). Na busca, um nome de fornecedor com erro de grafia só é aceito com um único candidato plausível ou, no segundo caminho, quando um único candidato tem pagamento com data e valor compatíveis ([D-004](docs/DECISOES.md), [D-021](docs/DECISOES.md)).

## Legenda das referências

Ao longo do texto aparecem códigos como `D-021` e expressões como "regra 5". Esta legenda diz do que se trata cada um.

### Decisões do projeto

Um código `D-nnn` é uma **decisão** do projeto, numerada na ordem em que foi tomada. O enunciado do case deixa pontos em aberto, e cada escolha ficou registrada com contexto, opções, justificativa e como reverter em [`docs/DECISOES.md`](docs/DECISOES.md). O bloco abaixo, que abre ao clicar, traz as 13 que este README cita; a lista completa tem 30 decisões. Os números saltam porque o bloco mostra só as decisões citadas aqui; as outras estão em `DECISOES.md`, e a D-030 está reservada e não foi usada.

<details>
<summary><b>Ver as 13 decisões</b> (código, assunto e o que significa)</summary>

<br>

| Código | Assunto | Em palavras simples |
|---|---|---|
| [D-001](docs/DECISOES.md#d-001-nomes-e-grafia-das-colunas-do-predicoescsv) | Nomes das colunas do `predicoes.csv` | O site do case escreve alguns nomes com inicial maiúscula (`Id_pedido`), mas manda seguir o CSV de treino, que usa minúsculas. Ficou: `id_pedido`, `acao`, `protocolo`, `arquivo`, `justificativa`, `resposta_rascunho`. |
| [D-004](docs/DECISOES.md#d-004-o-que-significa-pagamento-identificável-erro-de-grafia-e-valor-aproximado) | O que é um "pagamento identificável" | Erro de grafia no nome do fornecedor ou valor aproximado só são aceitos quando sobra **um único** pagamento plausível. Para o nome, exige-se ainda margem clara sobre o segundo mais parecido e confirmação por data ou valor: nome parecido, sozinho, nunca basta. Com dúvida, pergunta ou escala. |
| [D-005](docs/DECISOES.md#d-005-ordem-de-precedência-das-regras) | Ordem das regras | O enunciado não diz o que vale quando duas regras se contradizem. Foi definida uma ordem fixa, em que a primeira regra que se aplica decide (tabela [Ordem das regras](#ordem-das-regras), logo acima). |
| [D-007](docs/DECISOES.md#d-007-uso-de-llm) | Uso de LLM | A decisão é tomada por regras escritas em código. Um LLM (IA que lê e escreve texto) só poderia ajudar a ler textos difíceis, e apenas se o ganho e o custo fossem medidos. Não foi usado; o motivo está em [O que ficou fora de escopo](#o-que-ficou-fora-de-escopo). |
| [D-008](docs/DECISOES.md#d-008-ambiente) | Versão do Python | O projeto foi desenvolvido em Python 3.14.6. O mínimo pedido é o 3.11: a suíte de testes passa nele (e em 3.12 e 3.13), mas o pipeline completo sobre a base só foi executado em 3.14.6. |
| [D-009](docs/DECISOES.md#d-009-etl-determinístico-com-ml-apenas-como-apoio) | ETL por regras, ML só como apoio | ETL é o caminho que extrai, ajusta e organiza os dados (extrair, transformar, carregar). Aqui ele segue regras fixas, e a decisão final também. Aprendizado de máquina só poderia apoiar a busca de nomes parecidos e a leitura de campos difíceis, e uma "segunda opinião" só poderia rebaixar enviar para perguntar ou escalar, nunca liberar um envio. Motivo: o pior erro é enviar a quem não pode, e há só 200 exemplos corrigidos. |
| [D-015](docs/DECISOES.md#d-015-quem-é-o-solicitante-e-qual-é-a-sua-área) | Quem pediu e qual é a sua área | A área define a permissão e vem sempre do **cadastro**, encontrada pelo e-mail ou pelo id do Slack. O que o pedido ou a assinatura do e-mail diz sobre a área não é usado para decidir, porque qualquer um pode escrever qualquer coisa. |
| [D-021](docs/DECISOES.md#d-021-nome-aproximado-limiar-margem-nome-ambíguo-e-a-alternativa-a) | Nome aproximado e a "alternativa A" | Regras para o nome de fornecedor escrito com erro. No primeiro caminho, só vale um único nome parecido o bastante, com margem clara. Se o nome continua ambíguo, o segundo caminho (**alternativa A**) aceita o fornecedor se só ele tem um pagamento com a data **e** o valor do pedido. Mudou 284 dos 7.800 pedidos e foi motivada por erros do gabarito: veja a ressalva em [Resultados medidos](#gabarito-de-treino-200-pedidos). |
| [D-025](docs/DECISOES.md#d-025-quando-há-dúvida-sobre-a-permissão-escalar) | Na dúvida sobre permissão, escalar | Lista os casos que vão ao financeiro: quem pediu não está no cadastro, centro de custo desconhecido, cópias do mesmo pagamento com centros diferentes e registro sem dado essencial. Diz também que um pedido de quem é de Finanças só segue adiante se for da folha; os demais escalam. |
| [D-026](docs/DECISOES.md#d-026-vários-pagamentos-possíveis-perguntar-ou-escalar) | Vários pagamentos possíveis | Se o pedido pode ser mais de um pagamento, o agente pergunta só o que falta (data, valor, ou razão social ou CNPJ quando o nome é ambíguo). Se quem pediu não tem permissão para nenhum deles, escala. |
| [D-028](docs/DECISOES.md#d-028-protocolo-e-arquivo-por-ação) | `protocolo` e `arquivo` por ação | Como preencher essas duas colunas do `predicoes.csv`. Segue o CSV de treino: além de `enviar`, elas aparecem em algumas escaladas e perguntas, para o financeiro conferir. |
| [D-029](docs/DECISOES.md#d-029-centro-de-custo-escrito-diferente-do-padrão-do-fornecedor) | Centro de custo diferente do padrão do fornecedor | Se o centro de custo escrito no pagamento difere do padrão do fornecedor, o agente escala em vez de enviar. Evita mandar um comprovante, inclusive o da folha, para a área errada. |
| [D-031](docs/DECISOES.md#d-031-entrega-da-resposta-ao-solicitante) | Entrega da resposta a quem pediu | O case pede a decisão e um rascunho de resposta, mas não diz por onde a resposta chega a quem pediu. Nada é enviado nem integrado: o canal de volta e a revisão do financeiro são hipótese de produção. |

</details>

### Regras da política

"Regra 1" a "regra 6" são as seis regras da política de atendimento do case, em resumo. A ordem em que o agente as confere está na tabela [Ordem das regras](#ordem-das-regras), que não segue esta numeração.

| Regra | Tema | O que a política manda |
|:-:|---|---|
| 1 | Folha de pagamento | O comprovante da folha (centro de custo `CC-RH-02`) só vai para quem é de RH ou Finanças. Outra área: escalar. |
| 2 | Dono do centro de custo | Só se envia para a área dona do centro de custo. Se o comprovante não traz centro, vale o padrão do fornecedor. |
| 3 | Pagamentos diferentes | Se o pedido pode ser mais de um pagamento, perguntar data ou valor. Registros com o mesmo protocolo (2ª via ou cópia) são o mesmo pagamento, e vale a 2ª via, a mais recente. |
| 4 | Dados bancários | Na resposta, nunca mostrar a conta de destino completa (no máximo os 4 últimos dígitos) e omitir o código de barras. |
| 5 | Nenhum comprovante | Se nenhum registro corresponde, escalar, sem inventar nem aproximar um registro. |
| 6 | Pouca informação | Sem o mínimo para achar o pagamento (por exemplo, só o fornecedor, que tem vários pagamentos): perguntar data ou valor. |

## Como rodar do zero

> [!TIP]
> **Sem a base à mão?** Os passos 1, 2 e 5 bastam para rodar os 315 testes, que usam só dados sintéticos. O pipeline completo (passos 3 e 4) precisa da base.

> [!NOTE]
> **Veja antes de rodar.** Há uma gravação de tela, sem áudio (8 MB), do passo a passo abaixo, feita em 16/12/2026 num clone limpo do repositório, no macOS. Abra a [Release v1.0](https://github.com/ConectAri/nextai-comprovantes/releases/tag/v1.0) e clique em `demonstracao-rodar-do-zero.mp4`, em "Assets". O vídeo é uma evidência complementar: o que vale é o conteúdo do repositório.

### 1. Requisitos

- Python 3.11 ou superior. O projeto foi desenvolvido em Python 3.14.6 ([D-008](docs/DECISOES.md)), no macOS, onde rodaram os testes e o pipeline completo. Em 16/12/2026, num clone limpo do GitHub, em Linux e sem a base, os 315 testes e o `ruff` também passaram em **3.11, 3.12 e 3.13**. O pipeline completo sobre a base **só foi executado em 3.14.6**.
- Git e um terminal: macOS, Linux ou Windows (PowerShell ou Prompt de Comando). Os comandos de **Windows** ficam nos blocos "No Windows" e **não foram executados**: o projeto foi desenvolvido e testado em macOS. A leitura e a gravação de arquivos usam codificação explícita e o `predicoes.csv` é sempre gravado com fim de linha `\n`, mas o SHA-256 no Windows não foi medido.
- **Ambiente em que foi executado:** macOS, Python 3.14.6, no terminal do IntelliJ IDEA Ultimate. Nele rodaram os 315 testes automatizados (`pytest`) e o pipeline completo. O IntelliJ é só o editor usado, não é requisito.

### 2. Instalar

No **macOS ou Linux**:

```bash
git clone https://github.com/ConectAri/nextai-comprovantes.git
cd nextai-comprovantes
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

<details>
<summary><b>No Windows</b> (PowerShell ou Prompt de Comando)</summary>

<br>

No **PowerShell**:

```powershell
git clone https://github.com/ConectAri/nextai-comprovantes.git
cd nextai-comprovantes
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

No **Prompt de Comando** (cmd), troque a ativação por `.venv\Scripts\activate.bat`.

- Se o `python` não for reconhecido, use `py` no lugar (por exemplo, `py -m venv .venv`).
- Se o PowerShell bloquear o `Activate.ps1`, use o Prompt de Comando, que não tem esse bloqueio.

</details>

As dependências (`pandas`, `pyarrow`, `lxml`, `openpyxl`, `rapidfuzz`, `pytest`, `ruff`) estão fixadas em `requirements.txt`. O pipeline não usa API, chave nem token e não lê configuração de variável de ambiente (o `PYTHONPATH` só indica onde está o código).

### 3. Colocar a base

Copie a base recebida para `data/raw/base_candidato/` (crie as pastas). A figura mostra onde cada arquivo fica:

<p align="center">
  <img src="docs/img/base-estrutura.svg" alt="Estrutura da pasta data/raw/base_candidato/: cadastros em centros_de_custo.xlsx (3 abas); comprovantes com 100 arquivos xml, 50 txt e 25 xlsx; pedidos com pedidos.csv, slack_export.json e emails (.eml); treino/respostas_treino.csv com o gabarito de 200 pedidos; e politica_atendimento.md e dicionario_layouts.md, só para leitura. A pasta fica só no computador e o Git nunca a recebe." width="100%">
</p>

<details>
<summary><b>Ver a estrutura em texto</b> (para conferir as pastas)</summary>

<br>

```
data/raw/base_candidato/
├── centros_de_custo.xlsx
│   └── abas: centros_de_custo, fornecedores, solicitantes
├── comprovantes/
│   ├── xml/                       # 100 arquivos .xml
│   ├── txt/                       # 50 arquivos .txt
│   └── excel/                     # 25 arquivos .xlsx
├── pedidos/
│   ├── pedidos.csv                # 3.000 pedidos
│   ├── slack_export.json          # 3.000 pedidos
│   └── emails/                    # 2.000 arquivos .eml
├── treino/
│   └── respostas_treino.csv       # gabarito dos 200 pedidos de treino
├── politica_atendimento.md        # só para leitura: o código não lê
└── dicionario_layouts.md          # só para leitura: o código não lê
```

</details>

Para usar outra pasta, passe `--base CAMINHO` a qualquer comando. O Git nunca recebe esses arquivos.

### 4. Rodar o pipeline

Cada etapa lê o resultado da anterior. A partir da raiz do repositório, no **macOS ou Linux**:

```bash
export PYTHONPATH=src
python -m nextai.parsers      # comprovantes -> data/processed/comprovantes.parquet
python -m nextai.pedidos      # pedidos      -> data/processed/pedidos.parquet
python -m nextai.busca        # busca        -> data/processed/busca.parquet
python -m nextai.decisao      # decisões     -> data/processed/decisoes.parquet
python -m nextai.predicoes    # gera e valida o predicoes.csv, na raiz
python -m nextai.avaliacao    # mede no gabarito -> data/processed/avaliacao.md
```

> [!NOTE]
> No terminal saem só **agregados** (contagens), nunca linhas da base. O `nextai.predicoes` grava num arquivo temporário, valida e só então substitui o `predicoes.csv`: se a validação falhar, o arquivo anterior fica como está.

O `nextai.predicoes` recalcula as decisões na ordem adotada (`base`) e exclui os 200 pedidos do gabarito: o arquivo traz os 7.800 restantes.

<details>
<summary><b>Como saber que deu certo</b> (3 conferências no fim do pipeline)</summary>

<br>

No **macOS ou Linux**, na raiz do repositório:

```bash
# 1) o arquivo gerado é idêntico ao publicado: não deve imprimir nada
git status -s predicoes.csv

# 2) a "impressão digital" (SHA-256) é a esperada: deve imprimir "predicoes.csv: OK"
echo "f6be1dc0733aab91d09d66a400840c99652f5c19096f0353fe94877a1ef85fb0  predicoes.csv" | shasum -a 256 -c -

# 3) as contagens por ação: enviar 3.880, pedir_informacao 1.959 e escalar 1.961
python -c "import pandas as pd; print(pd.read_csv('predicoes.csv').acao.value_counts())"
```

No Windows, a impressão digital sai com `Get-FileHash predicoes.csv -Algorithm SHA256` (não testado). Se a base for outra, ou se o código mudar, o valor muda, e isso é esperado.

</details>

<details>
<summary><b>Se algo der errado</b> (os erros mais comuns e o que fazer)</summary>

<br>

- **`No module named 'nextai'`:** o `PYTHONPATH` não está definido neste terminal. Rode `export PYTHONPATH=src` de novo (a variável vale só para o terminal em que foi definida). O `pytest` não precisa dela.
- **`FileNotFoundError: ... centros_de_custo.xlsx`:** a base não está em `data/raw/base_candidato/`, ou há uma pasta a mais no caminho. Confira o passo 3, ou aponte a pasta com `--base CAMINHO`.
- **`command not found: pytest` ou `ruff`:** o ambiente virtual não está ativo. Rode `source .venv/bin/activate`; o prompt passa a mostrar `(.venv)`.
- **`command not found: python` (macOS):** use `python3` só para criar o ambiente (`python3 -m venv .venv`). Depois de ativá-lo, `python` funciona.
- **O SHA-256 não bate:** confira, nesta ordem, se as seis etapas rodaram na ordem, se a base é a original e completa e se as dependências são as do `requirements.txt`.

</details>

<details>
<summary><b>No Windows</b> (PowerShell ou Prompt de Comando; não testado pelo autor)</summary>

<br>

Só muda a primeira linha, que diz ao Python onde está o código. Os outros comandos são iguais.

No **PowerShell**:

```powershell
$env:PYTHONPATH = "src"
python -m nextai.parsers
python -m nextai.pedidos
python -m nextai.busca
python -m nextai.decisao
python -m nextai.predicoes
python -m nextai.avaliacao
```

No **Prompt de Comando** (cmd), a primeira linha é `set PYTHONPATH=src`.

A variável vale só para aquele terminal. O comando opcional da D-021, que no macOS ou Linux começa com `PYTHONPATH=src`, fica assim no PowerShell: defina `$env:PYTHONPATH = "src"` e, na linha seguinte, rode `python scripts/medir_nome_ambiguo.py`.

</details>

<details>
<summary><b>Quanto tempo leva?</b></summary>

<br>

<p align="center">
  <img src="docs/img/tempo-execucoes.png" alt="Duas execuções do pipeline do zero, numa cópia limpa: 125 segundos (02:05) e 132 segundos (02:12), com o tempo de cada etapa" width="100%">
</p>

**Por que medimos isso, em palavras simples.** Um projeto só é confiável se outra pessoa conseguir rodá-lo sozinha. Por isso, em vez de testar no computador de quem escreveu o código, baixamos uma **cópia limpa** do repositório, sem nenhum arquivo que só existe na máquina do autor, e rodamos tudo **do zero**. Repetimos duas vezes para ver se o resultado muda de uma vez para outra: o arquivo final saiu **idêntico** (mesmo SHA-256, uma espécie de impressão digital do arquivo, que muda se um único caractere mudar) e só o tempo variou um pouco. Assim, quem for conferir o trabalho sabe quanto tempo esperar.

Medido em duas execuções numa cópia limpa do repositório, na máquina do autor (com o código de antes da alternativa A) o pipeline inteiro levou cerca de 2 minutos: somando as etapas, 125 s e 132 s (instalar as dependências: 23 a 27 s; `nextai.parsers`: 61 a 64 s; cada uma das outras etapas: 13 s ou menos). Os tempos variam com a máquina. Com a alternativa A, a execução do zero numa cópia limpa **não foi repetida**: o tempo e a igualdade do SHA-256 nessa condição não foram medidos de novo.

</details>

<details>
<summary><b>Comandos opcionais</b> (outro formato do arquivo, outra ordem de precedência, perfilamento e remedição da D-021)</summary>

<br>

| Para quê | Comando | Decisão |
|---|---|---|
| Voltar ao formato em que `protocolo` e `arquivo` só aparecem em `enviar` | `python -m nextai.predicoes --formato estrito` | [D-028](docs/DECISOES.md) |
| Medir a outra ordem de precedência sem sobrescrever o resultado | `python -m nextai.decisao --ordem permissao_antes --saida data/processed/decisoes_alt.parquet` | [D-005](docs/DECISOES.md) |
| Perfilar a base, que deu origem ao relatório de qualidade (grava `data/processed/perfil.json`) | `python scripts/perfilar_base.py` | [Qualidade dos dados](docs/qualidade_dados.md) |
| Remedir o nome aproximado (nome ambíguo, alternativas A e B e teste de risco), com o pipeline já rodado. Imprime só contagens e sai com código 1 se alguma diferir da D-021 | `PYTHONPATH=src python scripts/medir_nome_ambiguo.py` | [D-021](docs/DECISOES.md) |

</details>

### 5. Testes e estilo

```bash
pytest -q
ruff check .
ruff format --check .
```

Os testes usam só dados sintéticos criados no próprio teste. Eles rodam sem a base.

<details>
<summary><b>O que os 315 testes comprovam</b> (por formato de arquivo e por regra da política)</summary>

<br>

Com destaque para o tratamento e a leitura de cada formato:

| O que é comprovado | Arquivo de teste |
|---|---|
| Leitura dos comprovantes em **XML** (os 2 layouts), conserto de defeitos e marca de registro truncado | `tests/test_parser_xml.py` |
| Leitura dos comprovantes em **TXT** (os 3 layouts: pipe, ponto e vírgula e largura fixa), rodapé e arquivo que não é UTF-8 | `tests/test_parser_txt.py` |
| Leitura dos comprovantes em **Excel** (cabeçalho e abas que variam, aba oculta, linha de total) | `tests/test_parser_excel.py` |
| Tabela única de comprovantes e códigos de defeito | `tests/test_tabela.py` |
| Leitura dos pedidos em **CSV**, **Slack** (JSON) e **e-mail** (`.eml`), e a tabela única de pedidos | `tests/test_pedidos_leitores.py`, `tests/test_pedidos_tabela.py` |
| Extração de data, valor e fornecedor do texto livre | `tests/test_pedidos_extracao.py` |
| Busca do pagamento certo | `tests/test_busca.py` |
| As regras da política: um teste por regra (1, 2, 3, 5 e 6) mais os casos de borda | `tests/test_politica.py` |
| Regra 4 (conta mascarada, sem código de barras) e a guarda de segurança das respostas | `tests/test_mascaramento.py` |
| Ordem de precedência e redação das respostas | `tests/test_decisao.py` |
| Validação e publicação do `predicoes.csv` | `tests/test_predicoes.py` |
| Avaliação no gabarito, conferências sem gabarito, perfilamento e medição da D-021 | `tests/test_avaliacao.py`, `tests/test_conferencias.py`, `tests/test_perfilar_base.py`, `tests/test_medir_nome_ambiguo.py` |

</details>

## O que o repositório entrega

Todos os documentos e pastas do repositório. Abra a lista para ver cada um e onde está; os 8 itens que o case pede estão logo abaixo, em "Os 8 itens do case".

<details>
<summary><b>Ver todos os arquivos entregues</b> (11 itens)</summary>

<br>

| Item | Onde |
|---|---|
| Predições dos 7.800 pedidos sem gabarito | [`predicoes.csv`](predicoes.csv) |
| Código do agente (parsers, pedidos, busca, política, decisão, máscara, predições, avaliação) | [`src/nextai/`](src/nextai) |
| Testes automatizados | [`tests/`](tests) |
| Relatório de qualidade dos dados | [`docs/qualidade_dados.md`](docs/qualidade_dados.md) (e `scripts/perfilar_base.py`) |
| Decisões e premissas, com contexto, opções, escolha e como reverter | [`docs/DECISOES.md`](docs/DECISOES.md) |
| Avaliação: matriz de confusão, classes de erro e limites | [`docs/avaliacao.md`](docs/avaliacao.md) |
| Arquitetura, alternativas descartadas e pontos de intervenção humana | [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) |
| Estimativa de custo: gasto no exercício, projeção para produção e otimização | [`docs/CUSTO.md`](docs/CUSTO.md) |
| Visão geral para a avaliação: um resumo por critério, com a prova de cada afirmação | [`docs/RELATORIO_TECNICO.md`](docs/RELATORIO_TECNICO.md) |
| Registro de uso de IA | [`docs/REGISTRO_IA.md`](docs/REGISTRO_IA.md) |
| Gravação do rodar do zero, sem áudio (evidência complementar, fora do histórico do Git) | [Release v1.0](https://github.com/ConectAri/nextai-comprovantes/releases/tag/v1.0), arquivo `demonstracao-rodar-do-zero.mp4` |

</details>

### Os 8 itens do case

| # | Item do case | Onde está |
|---|---|---|
| 1 | README completo | Este arquivo |
| 2 | Organização de pastas | [Estrutura do repositório](#estrutura-do-repositório), neste arquivo |
| 3 | Decisões de arquitetura | [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) e [`docs/DECISOES.md`](docs/DECISOES.md) |
| 4 | Testes automatizados | [`tests/`](tests) (como rodar: [Testes e estilo](#5-testes-e-estilo)) |
| 5 | Relatório de qualidade dos dados | [`docs/qualidade_dados.md`](docs/qualidade_dados.md) |
| 6 | `predicoes.csv` | [`predicoes.csv`](predicoes.csv) |
| 7 | Registro do uso de IA | [`docs/REGISTRO_IA.md`](docs/REGISTRO_IA.md) |
| 8 | Estimativa de custo | [`docs/CUSTO.md`](docs/CUSTO.md) |

Também fazem parte: `requirements.txt`, `pyproject.toml`, `LICENSE` (MIT) e o `CLAUDE.md`, com as instruções do projeto para o Claude Code, ferramenta usada no desenvolvimento.

### Colunas do `predicoes.csv`

`id_pedido`, `acao`, `protocolo`, `arquivo`, `justificativa`, `resposta_rascunho`, nessa ordem, em UTF-8, com fim de linha LF ([D-001](docs/DECISOES.md)).

- O site do case escreve `Id_pedido`, `Protocolo`, `Arquivo` e `Justificativa` com inicial maiúscula, mas pede "o padrão do CSV de treino", que usa minúsculas (`id_pedido`, `acao`, `protocolo`, `arquivo`, `motivo`). Seguimos o CSV de treino, e a `justificativa` corresponde à `motivo` dele. Trocar a grafia custa uma linha de código ([D-001](docs/DECISOES.md)).
- `acao` é a **única** coluna que autoriza um envio. `protocolo` e `arquivo` também aparecem em algumas escaladas e perguntas, para o financeiro conferir ([D-028](docs/DECISOES.md)).
- `resposta_rascunho` tem até 5 linhas e nunca traz conta de destino nem código de barras.

## O que foi implementado

O projeto tem 8 partes, da leitura dos arquivos até os testes. Abra a lista para ver o que cada uma faz. Detalhes e justificativas em [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).

<details>
<summary><b>Ver as 8 partes</b> (leitura, busca, política, decisão, predições, avaliação e testes)</summary>

<br>

1. **Leitura dos comprovantes** (`nextai.parsers`): XML (2 layouts), TXT (3 layouts) e Excel (3 famílias de colunas) viram uma tabela única de 150.000 registros, com o valor original, o valor normalizado e os defeitos de cada campo. Linhas quebradas são recuperadas quando possível; nada é completado.
2. **Leitura dos pedidos** (`nextai.pedidos`): CSV, Slack e e-mail viram uma tabela única de 8.000 pedidos. Fornecedor, data, valor e forma saem por regex e regras. A área do solicitante vem sempre do cadastro, nunca do texto.
3. **Busca do comprovante** (`nextai.busca`): chave exata primeiro; nome aproximado só com candidato único, margem sobre o segundo e confirmação por data ou valor. Se o nome continua ambíguo, um segundo caminho (alternativa A da [D-021](docs/DECISOES.md)) aceita o único fornecedor do cadastro com um único pagamento em que data **e** valor conferem, e a justificativa registra isso. Registros com o mesmo protocolo são um só pagamento, e vale a 2ª via.
4. **Política em código** (`nextai.politica`): as 6 regras do atendimento, mais as regras de segurança adicionais ([D-025](docs/DECISOES.md), [D-029](docs/DECISOES.md)), como funções puras e com testes.
5. **Decisão e resposta** (`nextai.decisao`, `nextai.mascaramento`): ordem de precedência configurável, respostas de modelo fixo e uma guarda que troca qualquer resposta suspeita pela escalada padrão.
6. **Predições** (`nextai.predicoes`): gera o `predicoes.csv` e o valida antes de entregá-lo.
7. **Avaliação** (`nextai.avaliacao`, `nextai.conferencias`): matriz de confusão e classes de erro no gabarito, teste de estresse de permissão e conferência das respostas, sem usar o gabarito.
8. **Testes**: 315 testes com `pytest`.

</details>

## O que ficou fora de escopo

São 9 limites que o projeto declara de propósito, para ninguém esperar mais do que ele entrega. Abra a lista para ver cada um.

<details>
<summary><b>Ver os 9 pontos</b> (o que o agente não faz e o que não afirmamos)</summary>

<br>

- **LLM no pipeline.** Não é usado ([D-007](docs/DECISOES.md), [D-009](docs/DECISOES.md)).

  **Por quê, em palavras simples.** Um LLM é um programa de IA que lê e escreve texto como uma pessoa. Ele é ótimo para conversar, mas três coisas pesaram contra ele neste agente:

  1. **Mesmo pedido, mesma resposta.** Um LLM pode responder de um jeito hoje e de outro amanhã. Aqui, o mesmo pedido precisa gerar sempre a mesma decisão.
  2. **Ele pode "completar" o que não sabe.** Às vezes um LLM preenche a lacuna com algo que parece certo. A política manda o contrário: se não há comprovante correspondente, escalar, sem inventar nem aproximar (regra 5). O pior erro possível é entregar um comprovante a quem não tem permissão, e esse risco não vale a pena.
  3. **Dá para explicar cada decisão.** Com as regras escritas em código, cada resposta traz, na coluna `justificativa`, a regra aplicada, e o financeiro ou uma auditoria conseguem conferir. Com um LLM, mostrar o "porquê" é bem mais difícil.

  Duas coisas ajudaram a decidir: as 6 regras da política já são claras o bastante para virar código, e havia só 200 exemplos corrigidos, pouco para ensinar um modelo com segurança.

  **O que isso muda na prática.** O repositório não tem chaves (a "senha" de acesso a um serviço de IA pago) nem gasto com API. O custo do exercício, a projeção para produção e o cenário opcional com LLM, que **não** foi implementado, estão em [`docs/CUSTO.md`](docs/CUSTO.md).

  **E no futuro?** Um LLM só poderia entrar como apoio para *ler* pedidos escritos de forma muito diferente dos conhecidos. A decisão continuaria sendo das regras, e ele só entraria se o ganho e o custo fossem medidos.
- **Enviar mensagens.** O agente não manda e-mail nem mensagem no Slack e não anexa arquivos: ele gera a decisão e um rascunho de resposta. O caminho de volta ao solicitante é uma hipótese de produção, com revisão do financeiro antes do envio ([D-031](docs/DECISOES.md), [Entrega da resposta](docs/ARQUITETURA.md#entrega-da-resposta-ao-solicitante)).
- **Conferir quem é o remetente.** O e-mail ou o id do Slack do pedido são tomados como verdadeiros ([D-015](docs/DECISOES.md)).
- **Conversa de acompanhamento.** O pipeline é em lote e cada pedido é independente: a resposta a uma pergunta não é lida de volta.
- **Redações novas de pedido.** As regras de extração cobrem os moldes da base; uma redação diferente pode ficar sem campo e cair em `pedir_informacao` ([limites](docs/qualidade_dados.md#95-limites)).
- **Outras formas de afrouxar o nome aproximado.** A alternativa A foi adotada como segundo caminho ([D-021](docs/DECISOES.md)). A B (resolveria 110 pedidos) e a regra de antes, sozinha, não foram adotadas. Para voltar à regra de antes: `alternativa_a=False` em `resolver_fornecedor`, ou a tag `regra-conservadora` (commit `80bdcfc`, com o `predicoes.csv` de SHA-256 `94fdb195…`).
- **Estimativa de horas ou de economia.** Não foi medida e não é afirmada.
- **Python 3.11 com a base.** Os 315 testes passam em 3.11, 3.12 e 3.13 (Linux, clone limpo, sem a base), mas o pipeline completo sobre a base só foi executado em 3.14.6, no macOS.
- **Windows.** Os comandos estão no README, mas não foram executados: o projeto foi desenvolvido e testado em macOS. O código usa codificação explícita e grava o `predicoes.csv` com fim de linha `\n`; o SHA-256 no Windows não foi medido.

</details>

## Como o projeto evoluiu

![Linha do tempo no estilo do histórico do Git, com seis fases (fundação, dados, decisão, entrega, refino e fechamento) e os códigos de commits reais](docs/img/evolucao.svg)

*Marcos de 14 a 16/12/2026. Cada código é o hash curto de um commit deste repositório (`git log`); o histórico completo tem mais commits do que os mostrados.*

## Resultados medidos

### Gabarito de treino (200 pedidos)

O gabarito só mede: nem a busca nem a decisão o leem. Fonte: [`docs/avaliacao.md`](docs/avaliacao.md), seção 4.

| gabarito \ decisão | enviar | pedir_informacao | escalar | revocação |
|---|---|---|---|---|
| enviar | 100 | 0 | 0 | 100,0% |
| pedir_informacao | 0 | 50 | 0 | 100,0% |
| escalar | 0 | 0 | 50 | 100,0% |
| precisão | 100,0% | 100,0% | 100,0% | |

- **Acerto:** 200 de 200. **Ressalva:** os 200 foram consultados durante o desenvolvimento e os 10 erros que sobravam motivaram a alternativa A da [D-021](docs/DECISOES.md); isso não estima o acerto nos 7.800. Antes da A eram 190 de 200 (95,0%), com 90 envios, 10 perguntas onde o gabarito manda enviar e 0 erros graves.
- **Erros graves** (enviar quando não devia, ou enviar outro comprovante): **0**.
- **Erros médios** (perguntar quando o gabarito manda enviar, o lado seguro): 0 (eram 10 antes da A, todos com a mesma causa: fornecedor escrito com erro e parecido com mais de uma empresa).
- **Erros leves** (perguntar x escalar): 0.
- **Limite estatístico (95%, regra de três):** com 0 erros graves, a taxa real poderia chegar a 3,0% entre os 100 casos em que o gabarito não manda enviar, e a 3,0% entre os 100 envios feitos.
- **Cuidado:** os 200 não são uma amostra separada, porque foram consultados durante o desenvolvimento. Os números tendem a ser otimistas para os outros 7.800.

### Conferências sem gabarito (8.000 pedidos)

Fonte: [`docs/avaliacao.md`](docs/avaliacao.md), seção 4.

- As duas ordens de precedência dão a mesma ação em todos os 8.000 pedidos (0 diferenças).
- **Teste de estresse de permissão:** a área do solicitante foi trocada por cada uma das 8 áreas do cadastro, em 5.179 pedidos com pagamento único: 41.432 combinações. Houve 5.119 envios, exatamente os esperados por um critério escrito à parte, e **0 violações**. Antes da A eram 4.891 pedidos, 39.128 combinações e 4.831 envios.
- **Conferência das respostas:** 12 verificações (até 5 linhas, fornecedor, data e valor corretos no envio, a pergunta diz o que falta, a escalada avisa o financeiro, nenhuma sequência longa de dígitos), com 0 problemas.

### `predicoes.csv` (7.800 pedidos sem gabarito)

Contagens feitas no próprio arquivo.

| ação | pedidos | % |
|---|---|---|
| enviar | 3.880 | 49,7% |
| pedir_informacao | 1.959 | 25,1% |
| escalar | 1.961 | 25,1% |

Antes da alternativa A da D-021, eram 3.602 (46,2%), 2.237 (28,7%) e 1.961 (25,1%). Das 284 linhas que mudaram, 278 passaram de `pedir_informacao` para `enviar` (regra 2), 6 continuam `pedir_informacao` (regra 3) e nenhuma virou `escalar`. As 284 trazem na justificativa "Nome do fornecedor aproximado e confirmado por data e valor.", para conferência prioritária do financeiro.

- **Escalonamentos (1.961):** 1.169 por falta de permissão, com o pagamento identificado (`protocolo` e `arquivo` preenchidos); 765 sem comprovante utilizável; 25 de solicitantes de Finanças fora da folha; 2 sem permissão para nenhum de vários pagamentos possíveis.
- **Perguntas (1.959):** 984 por haver mais de um pagamento possível (3 delas por nome ainda ambíguo) e 975 porque o pedido não identifica o pagamento.
- **SHA-256:** `f6be1dc0733aab91d09d66a400840c99652f5c19096f0353fe94877a1ef85fb0`. O mesmo valor saiu em duas gerações seguidas, a segunda refazendo todo o pipeline a partir da base. O valor de antes da A, `94fdb195e59d4ee8f1ff6124bf80e06645e8ba4f78d09052b95f1f93de5470e1`, está na tag `regra-conservadora`.

Para conferir as contagens por ação:

```bash
python -c "import pandas as pd; print(pd.read_csv('predicoes.csv').acao.value_counts())"
```

Não há gabarito para esses 7.800 pedidos: os números acima mostram a distribuição das ações, não o acerto. A medida de acerto é a do gabarito de 200.

## Estrutura do repositório

```
.
├── README.md
├── CLAUDE.md                  # instruções do projeto para o Claude Code
├── predicoes.csv              # saída final: 7.800 pedidos
├── requirements.txt, pyproject.toml, LICENSE
├── scripts/
│   ├── perfilar_base.py       # perfilamento da base de comprovantes
│   └── medir_nome_ambiguo.py  # remede o nome aproximado da D-021 (só contagens)
├── src/nextai/
│   ├── parsers/               # XML, TXT e Excel -> tabela única de comprovantes
│   ├── pedidos/               # CSV, Slack e .eml -> tabela única de pedidos; extração de campos
│   ├── cadastros.py           # centros de custo, fornecedores e solicitantes
│   ├── busca.py               # identificação do pagamento
│   ├── politica.py            # as regras, como funções puras
│   ├── decisao.py             # ordem de precedência, resposta e decisoes.parquet
│   ├── mascaramento.py        # texto das respostas e guarda de segurança (regra 4)
│   ├── predicoes.py           # gera e valida o predicoes.csv
│   ├── avaliacao.py           # mede no gabarito
│   └── conferencias.py        # conferências que não usam o gabarito
├── tests/                     # pytest, só dados sintéticos
├── docs/
│   ├── ARQUITETURA.md
│   ├── CUSTO.md               # estimativa de custo
│   ├── RELATORIO_TECNICO.md   # visão geral para a avaliação, por critério
│   ├── DECISOES.md
│   ├── qualidade_dados.md
│   ├── avaliacao.md
│   └── REGISTRO_IA.md
└── data/                      # só o README é versionado; raw/ (a base) e processed/ ficam só na sua máquina
```

**As pastas que o case pede e onde estão:**

| O case pede pastas para | Onde está |
|---|---|
| Dados de entrada | `data/raw/` (a base do candidato, só na sua máquina e fora do Git). O [`data/README.md`](data/README.md) explica como preenchê-la |
| Código de tratamento | `src/nextai/parsers/` (comprovantes), `src/nextai/pedidos/` (pedidos) e `src/nextai/cadastros.py` |
| Agente | `src/nextai/busca.py`, `politica.py`, `decisao.py`, `mascaramento.py` e `predicoes.py` |
| Testes | `tests/` |
| Resultados | [`predicoes.csv`](predicoes.csv) na raiz, para ser achado de imediato, e as medições em [`docs/avaliacao.md`](docs/avaliacao.md); as saídas intermediárias ficam em `data/processed/`, fora do Git |

O código de tratamento e o agente moram no mesmo pacote, em módulos separados: cada etapa lê o arquivo da anterior ([`docs/ARQUITETURA.md`](docs/ARQUITETURA.md)).

## Dados e segurança

- **A base é fictícia** (fornecedores, CNPJs com prefixo 99, contas, pessoas e e-mails inventados), mas é tratada como sensível. Ela **não** está no repositório e **não deve** ser publicada nele; `data/`, `*.zip`, `*.parquet` e `.env` estão no `.gitignore`.
- **`data/processed/` fica só na sua máquina.** `comprovantes.parquet` tem contas de destino completas; `pedidos.parquet` tem nomes, e-mails e o texto dos pedidos.
- **O `predicoes.csv` é versionado.** Traz razão social, data e valor dos pagamentos enviados, além de protocolos e nomes de arquivo, porque a resposta ao solicitante exige fornecedor, data e valor. A validação de `nextai.predicoes` garante que nenhuma coluna tenha e-mail, CNPJ, nome de solicitante nem sequência longa de dígitos (conta ou código de barras).
- **Testes e documentos** usam só dados sintéticos ou exemplos mascarados.
- Não há chaves, tokens nem senhas no código ou no histórico.

## Licença

MIT. Veja [`LICENSE`](LICENSE).
