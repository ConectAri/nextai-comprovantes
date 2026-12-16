# Relatório técnico

Ponto de entrada para quem avalia o projeto. Ele **resume** e **aponta** o arquivo e a seção de cada prova, com o número, o comando ou o teste que a sustenta. Não repete os outros documentos: para o detalhe, siga os links. Os números foram reproduzidos por comando em 15/12/2026; a seção 7 traz cada um com o seu comando.

## Resumo

- **O que é:** um agente em lote, determinístico e sem LLM, que decide `enviar`, `pedir_informacao` ou `escalar` para cada pedido de comprovante (8.000 processados; 7.800 no `predicoes.csv`).
- **Desempenho no gabarito (200 pedidos):** 200 de 200. **Erros graves: 0.** **Ressalva:** os 200 foram consultados durante o desenvolvimento e os 10 erros que sobravam (190 de 200 antes da alternativa A da D-021) motivaram essa decisão; isso não estima o acerto nos 7.800.
- **`predicoes.csv` (7.800 sem gabarito):** 3.880 `enviar` (49,7%), 1.959 `pedir_informacao` (25,1%) e 1.961 `escalar` (25,1%). O acerto nesses pedidos **não foi medido**. Antes da alternativa A: 3.602 / 2.237 / 1.961; 284 linhas mudaram (278 de pergunta para envio, 6 seguem pergunta, nenhuma virou escalada).
- **Conformidade:** as 6 regras e as regras de segurança extras estão em código, cada regra com um teste; 0 violações em 41.432 combinações do teste de estresse de permissão.
- **Engenharia:** 315 testes passando e `ruff` limpo. O SHA-256 do `predicoes.csv` repetiu ao refazer o pipeline com a alternativa A; a execução do zero numa cópia limpa (cerca de 2 minutos, mesmo SHA-256) foi medida só antes dela.
- **Qualidade de dados:** 73 códigos de defeito descritos, com o tratamento de cada um: 19 corrigidos, 38 sinalizados e 16 descartados.
- **IA e custo:** 17 sessões registradas (3 no chat, 14 no Claude Code); API R$ 0,00; assinatura R$ 110,00, sem impostos.
- **Limites principais:** não há gabarito para os 7.800; os 200 foram consultados no desenvolvimento; o remetente do pedido não é autenticado; a apresentação é presencial e está fora do repositório.

## Mapa critério → evidência

| # | Critério | O que a banca olha | Onde está a prova | Status |
|---|---|---|---|---|
| 1 | Desempenho do agente | Ações do `predicoes.csv` (7.800) contra as esperadas, por tipo de ação | [`predicoes.csv`](../predicoes.csv); [`avaliacao.md`](avaliacao.md), seção 4; [seção 1](#1-desempenho-do-agente) deste relatório | Feito com limite: sem gabarito para os 7.800 |
| 2 | Conformidade com a política | As 6 regras; envio indevido é o erro mais grave | [Seção 2](#2-conformidade-com-a-política); [`ARQUITETURA.md`](ARQUITETURA.md), seções 4 e 5; [`DECISOES.md`](DECISOES.md) | Feito com limite: remetente não autenticado |
| 3 | Qualidade de engenharia | Pastas, testes, README, decisões de arquitetura, relatório de qualidade dos dados | [`README.md`](../README.md); [`tests/`](../tests); [`ARQUITETURA.md`](ARQUITETURA.md); [`qualidade_dados.md`](qualidade_dados.md); [seção 3](#3-qualidade-de-engenharia) | Feito (Python 3.11 não executado) |
| 4 | Julgamento crítico no uso de IA | Ferramentas e prompts, aceito e rejeitado, custo do exercício e da produção | [`REGISTRO_IA.md`](REGISTRO_IA.md); [`CUSTO.md`](CUSTO.md); [seção 4](#4-julgamento-crítico-no-uso-de-ia) | Feito com limite: a projeção de produção é hipótese |
| 5 | Comunicação com a banca | Apresentação para plateia de negócio (até 10 slides, 15 minutos) | [Seção 5](#5-comunicação-com-a-banca): o que o repositório oferece | Parte no repositório; a apresentação fica **fora do repositório** |

## 1. Desempenho do agente

**Em palavras simples.** Para cada pedido, o agente decide se envia o comprovante, pergunta o que falta ou passa o caso ao financeiro. Medi esse acerto nos 200 pedidos que têm gabarito. Os 7.800 pedidos do `predicoes.csv` não têm gabarito: sei como o agente se distribui entre as ações, não quanto ele acerta.

### 1.1 Matriz de confusão no gabarito (200 pedidos)

Fonte: [`avaliacao.md`](avaliacao.md), seção 4 (ordem `base`, a adotada). O gabarito só mede: nenhuma etapa o lê.

| gabarito \ decisão | enviar | pedir_informacao | escalar | revocação (acertos de total) |
|---|---|---|---|---|
| enviar | 100 | 0 | 0 | 100 de 100 (100,0%) |
| pedir_informacao | 0 | 50 | 0 | 50 de 50 |
| escalar | 0 | 0 | 50 | 50 de 50 |
| precisão (acertos de decisões) | 100 de 100 | 50 de 50 | 50 de 50 | |

Acerto: **200 de 200 (100,0%)**. A tabela completa e a ordem alternativa (`permissao_antes`, mesma matriz) estão em `avaliacao.md`.

> **Ressalva obrigatória:** os 200 foram consultados durante o desenvolvimento, e os 10 erros que sobravam motivaram a D-021 (alternativa A). Antes dela eram 190 de 200 (95,0%): 90 envios, 10 perguntas onde o gabarito mandava enviar e a precisão de `pedir_informacao` em 83,3%. O 200 de 200 **não estima o acerto nos 7.800**.

> **Erros graves (enviar a quem não devia, ou enviar outro comprovante): 0.** Erros médios (perguntar quando devia enviar, o lado seguro): 0 (eram 10 antes da A). Erros leves (perguntar no lugar de escalar, ou o contrário): 0.

**Limite estatístico** (95%, regra de três): com 0 erros graves, a taxa real poderia chegar a 3,0% entre os 100 casos em que o gabarito não manda enviar e a 3,0% entre os 100 envios feitos (antes da A: 3,3% entre 90). Zero erro em 200 não é risco zero.

### 1.2 Distribuição das ações no `predicoes.csv` (contada no arquivo)

| ação | pedidos | % de 7.800 |
|---|---|---|
| enviar | 3.880 | 49,7% |
| pedir_informacao | 1.959 | 25,1% |
| escalar | 1.961 | 25,1% |

Antes da alternativa A eram 3.602 (46,2%), 2.237 (28,7%) e 1.961 (25,1%). Nos 200 do gabarito, o agente decidiu 50,0%, 25,0% e 25,0% (`avaliacao.md`, seção 4). As proporções são próximas; isso mostra consistência, **não acerto**. A divisão por regra está na [seção 2.1](#21-as-seis-regras).

### 1.3 O que não foi medido

- **O acerto nos 7.800.** Não há gabarito, e este relatório não o estima.
- **Os 200 não são uma amostra separada.** Foram consultados durante o desenvolvimento (inspeção inicial, medições da busca, checagem de envios indevidos). Nenhuma regra foi ajustada a um pedido específico, mas o 200 de 200 tende a ser otimista para os outros pedidos: os 10 erros que sobravam motivaram a D-021.
- **Redações novas.** Os pedidos seguem poucos moldes; uma redação diferente pode ficar sem campo extraído e cair em `pedir_informacao` ([`avaliacao.md`](avaliacao.md), Limites).

### 1.4 A principal fonte provável de divergência com o gabarito oculto

É a regra do **nome aproximado** ([D-021](DECISOES.md)). Um fornecedor escrito com erro de grafia, parecido com mais de uma empresa, era perguntado. Hoje, depois da regra de sempre (candidato único, margem sobre o segundo e confirmação por data ou valor), há um segundo caminho, a **alternativa A**: aceita o único fornecedor do cadastro com pagamento de data **e** valor compatíveis. Que a A acerte nos 7.800 é uma **hipótese minha**, por analogia com o treino; não foi medida neles.

| Número | Valor | Fonte |
|---|---|---|
| Envios do gabarito que viravam pergunta antes da A | 10 de 100 (os 10 erros médios de antes); hoje 0 | `avaliacao.md`, seção 4 |
| Pedidos sem gabarito com nome ambíguo na regra de antes / com um só pagamento compatível | 289 / 271 | D-021; comando C13 |
| Empresas do cadastro com outra de similaridade 85 ou mais | 1.299 de 1.805 (máximo 95,8) | D-021 |
| Pedidos que a alternativa A resolve / que a B resolveria | 284 / 110 | D-021; comando C13 |
| Dos 284 da A: de pergunta para envio / seguem pergunta / viram escalada | 278 / 6 / 0 | D-021; comando C14 |
| Pedidos sem gabarito que continuam ambíguos depois da A (perguntas / escaladas) | 5 (3 / 2) | comando C11 |

**Por que a A, e sob que travas:** a autora adotou a A depois de a IA medir A e B. Ela exige data **e** valor, só vale fora da folha, só aceita fornecedor do cadastro com um pagamento assim, trata o nome pago fora do cadastro como concorrente, e a permissão (regras 1 e 2) é checada depois, sobre o pagamento achado. Os 284 pedidos têm uma nota na justificativa ("Nome do fornecedor aproximado e confirmado por data e valor.") para conferência prioritária do financeiro; essa fila **não está implementada**. No teste de risco, em 1.563 pedidos (de 2.073 testados) a busca real não escolheu nenhum pagamento errado, mas essa é uma estimativa com o nome certo, e 0 casos não provam risco zero. **Não sei quantos dos 284 o gabarito oculto manda enviar.** A medição está versionada em `scripts/medir_nome_ambiguo.py` (comando C13) e reproduz 289, 271, 284, 110, 2.073, 1.563, 0 e 0. O teste de risco usa a leitura do script original da sessão 5 (o fornecedor tem exatamente um pagamento com data e valor). Uma leitura anterior, mais próxima da redação da D-021, dá 2.071 e 1.561 e também 0 erros; a diferença está em quais pedidos entram (docstring do script e sessão 13). **Como voltar à regra de antes:** `alternativa_a=False` em `resolver_fornecedor`, ou a tag `regra-conservadora` (commit `80bdcfc`, `predicoes.csv` com SHA-256 `94fdb195…5470e1`).

## 2. Conformidade com a política

**Em palavras simples.** A política tem 6 regras. Todas estão em código, e cada uma tem pelo menos um teste. O erro mais grave é mandar o comprovante a quem não tem permissão; por isso, na dúvida, o agente pergunta ou passa ao financeiro, e nunca envia.

### 2.1 As seis regras

Evidência = contagem da regra na `justificativa` do `predicoes.csv` (comando C5, seção 7). Toda linha começa com a regra que decidiu: as contagens das regras 1, 2, 3, 5 e 6, mais as 25 da D-025, somam as 7.800 linhas (a regra 4 age na redação da resposta, não na decisão).

| Regra (resumo) | Onde está no código | Teste | Evidência medida |
|---|---|---|---|
| **1. Folha** (`CC-RH-02`): só RH ou Finanças recebem | `politica.py`: `areas_permitidas`, `financas_so_na_folha` | `test_regra_1_folha_so_para_rh_ou_financas` | 487 linhas: 292 `enviar` (152 de RH, 140 de Finanças) e 195 `escalar` (outras áreas) |
| **2. Área dona** do centro de custo; sem centro, vale o padrão do fornecedor | `politica.py`: `areas_permitidas`, `centro_do_pagamento` | `test_regra_2_so_a_area_dona_recebe` | 4.564 linhas: 3.588 `enviar`; 976 `escalar` (974 por centro de outra área, 2 sem permissão para nenhum de vários pagamentos). Antes da A: 4.286 e 3.310 |
| **3. Mais de um pagamento possível**: perguntar data ou valor; mesmo protocolo é o mesmo pagamento | `politica.py`: `regra_3_mais_de_um_pagamento`; `busca.py`: `agrupar_pagamentos` | `test_regra_3_varios_pagamentos_pergunta_o_que_falta`; `test_copias_sao_um_pagamento_e_vale_a_segunda_via` | 984 `pedir_informacao` (981 por vários pagamentos, 3 por nome ainda ambíguo). Antes da A: 1.262 (975 e 287) |
| **4. Dados bancários**: nunca a conta inteira nem o código de barras | `mascaramento.py` (modelos fixos e guarda); a busca não lê a conta | `test_guarda_reprova_conta_e_codigo_de_barras`; `test_guarda_aceita_os_quatro_ultimos_digitos` | 7.800 respostas: no máximo 4 linhas e 0 com 5 ou mais dígitos seguidos fora de data e valor (comando C6); 0 problemas nas 12 verificações de resposta |
| **5. Sem comprovante**: escalar, sem aproximar nem inventar | `politica.py`: `regra_5_sem_comprovante` | `test_regra_5_sem_comprovante_escala` | 765 `escalar` (708 sem comprovante; 57 com registro sem protocolo, incompleto ou inválido) |
| **6. Informação mínima**: o pedido não identifica o pagamento, perguntar | `politica.py`: `regra_6_informacao_minima` | `test_regra_6_sem_informacao_minima_pergunta` | 975 `pedir_informacao` |

O formato da resposta (até 5 linhas, em português, cordial) é verificado em todos os pedidos: [seção 2.3](#23-envio-indevido).

### 2.2 Regras de segurança além do texto da política

Todas só **restringem**: o pior efeito possível é perguntar ou escalar a mais. O quadro completo, com as alternativas descartadas, está em [`ARQUITETURA.md`](ARQUITETURA.md), seções 5 e 6.

| Decisão | O que faz | Motivo | Prova |
|---|---|---|---|
| [D-010](DECISOES.md), [D-013](DECISOES.md), [D-014](DECISOES.md), [D-023](DECISOES.md) | Registro sem protocolo, com valor negativo ou zero, e pagamento sem data ou valor (ou com data no futuro) nunca é escolhido | Sem protocolo não se sabe se duas linhas são o mesmo pagamento, e a resposta precisa citar data e valor | `test_pagamento_inelegivel_nunca_e_escolhido` (quatro casos); 3.880 `enviar`, todos com protocolo e arquivo |
| [D-011](DECISOES.md), [D-012](DECISOES.md) | Centro de custo desconhecido ou fornecedor fora do cadastro: escalar | Sem centro não há como checar a permissão | `test_centro_em_duvida_escala`; `test_centro_em_duvida_nao_libera_ninguem` |
| [D-015](DECISOES.md) | A área vem sempre do cadastro, nunca do texto do pedido | Qualquer um poderia escrever a área de um colega | `test_solicitante_desconhecido_escala_mesmo_assinando_como_um_colega`; 0 divergências nos 5.000 pedidos com área declarada |
| [D-024](DECISOES.md) | A coluna `restrito` do cadastro só restringe | Se o cadastro ganhar outro centro restrito, o erro possível é escalar demais | `test_centro_restrito_so_libera_quem_e_dona_e_esta_na_lista` |
| [D-025](DECISOES.md) | Solicitante fora do cadastro escala, antes de qualquer pergunta; Finanças só é solicitante na folha | Leitura literal da política: é a que envia menos | `test_financas_fora_da_folha_sempre_escala`; 25 `escalar` por essa regra |
| [D-026](DECISOES.md) | Vários pagamentos: sem permissão para nenhum, escalar; a pergunta não lista pagamentos | Quem pergunta pode não ter permissão para ver o pagamento | `test_multiplos_sem_permissao_para_nenhum_candidato_escala`; 2 `escalar` |
| [D-004](DECISOES.md), [D-021](DECISOES.md) | Nome aproximado só com candidato único, margem e confirmação; se continua ambíguo, só com data e valor de um único fornecedor do cadastro, fora da folha (alternativa A) | Há fornecedores diferentes com nomes até 93% parecidos | `test_grafia_errada_sem_data_nem_valor_que_confirme_nao_e_aceita`; `test_a_recusa_se_dois_nomes_tem_pagamento_compativel`; `test_a_nao_se_aplica_a_pedido_de_folha_com_nome`; `test_nome_aproximado_nao_libera_quem_nao_tem_permissao` |
| [D-029](DECISOES.md) | Centro escrito diferente do padrão do fornecedor escala; todo pagamento do fornecedor da folha conta como folha | Um centro errado mandaria a folha a outra área | `test_pagamento_comum_com_centro_diferente_do_padrao_escala`; `test_folha_com_centro_de_outra_area_escala`; 0 ações mudam nos 8.000 |
| [D-027](DECISOES.md), [D-028](DECISOES.md) | Respostas de modelo fixo com guarda; só a coluna `acao` autoriza envio | Um texto fixo não vaza o que nunca recebeu | `test_guarda_reprovada_vira_escalada_padrao`; `test_formato_do_treino_por_acao` |

### 2.3 Envio indevido

- **Camadas de proteção.** Nenhuma camada basta sozinha; são 12, listadas em [`ARQUITETURA.md`](ARQUITETURA.md#5-camadas-contra-envio-indevido): identificação do solicitante pelo cadastro, escalada de quem está fora dele, Finanças só na folha, permissão por centro de custo, centro diferente do padrão, elegibilidade do registro, nome aproximado com três condições, segundo caminho do nome ambíguo (alternativa A), pergunta sem listar pagamentos, respostas fixas com guarda, validação do `predicoes.csv` e o teste de estresse.
- **Teste de estresse de permissão** ([`avaliacao.md`](avaliacao.md#teste-de-estresse-de-permissão)): em 5.179 pedidos com pagamento único, a área do solicitante foi trocada pelas 8 áreas do cadastro (41.432 combinações). Houve 5.119 envios, os mesmos que um critério escrito à parte esperava, e **0 violações** (antes da A: 4.891 pedidos, 39.128 combinações e 4.831 envios). `test_estresse_acusa_uma_politica_frouxa` mostra que o critério reprova uma política frouxa.
- **Guarda da resposta:** mais de 5 linhas, ou mais de 4 dígitos seguidos (tirando data e valor), trocam a resposta pela escalada padrão. A conferência das 8.000 respostas procura 12 problemas e achou 0.
- **O que a validação do `predicoes.csv` garante** (`predicoes.py`, ver [`ARQUITETURA.md`](ARQUITETURA.md)): 7.800 linhas, ids únicos e fora do gabarito, cabeçalho exato, ação válida, `enviar` com um só protocolo e com arquivo que existe na base, no máximo 5 linhas por resposta, nenhum e-mail, CNPJ, nome de solicitante nem sequência longa de dígitos, e leitura idêntica pelo módulo `csv` e pelo `pandas`. O arquivo é gravado ao lado e só substitui o anterior se passar.
- **Atenção a quem consome o CSV:** 1.169 `escalar` trazem `protocolo` e `arquivo`, e 984 perguntas trazem `protocolo`, para o financeiro conferir. **Só `acao = enviar` autoriza envio** ([D-028](DECISOES.md)).

### 2.4 Limites

- **O remetente não é autenticado** ([D-015](DECISOES.md)): um e-mail ou id do Slack falsificado herdaria a permissão da pessoa. A revisão do financeiro antes do envio ([D-031](DECISOES.md)) é o que cobriria isso, e **não está implementada**.
- **O estresse testa só a permissão.** Não testa se o pagamento escolhido é o certo (no gabarito, 0 escolhas erradas em 130 pagamentos únicos) nem quem é o remetente.
- **O critério do estresse foi escrito pelo mesmo autor do motor:** se a leitura da política estiver errada, os dois erram. **Folha:** os 500 pedidos de folha apontam para só 4 pagamentos.
- **A guarda reconhece números,** não dado sensível escrito de outra forma.

## 3. Qualidade de engenharia

**Em palavras simples.** O código é organizado em pequenos módulos, cada etapa tem testes com dados inventados, e quem receber o repositório consegue refazer tudo do zero e chegar ao mesmo arquivo. Cada decisão e cada defeito dos dados estão escritos, com o motivo.

- **Pastas:** `src/nextai/` (parsers, pedidos, busca, política, decisão, máscara, predições, avaliação), `tests/`, `docs/`, `scripts/`. A árvore comentada está no [README](../README.md#estrutura-do-repositório).
- **Testes:** `pytest -q` passa com **315 testes**, só com dados sintéticos criados no próprio teste, e rodam sem a base. Por área: parsers e tabela de comprovantes 37; leitura dos pedidos 45; busca 41; política, decisão e máscara 84; predições 53; avaliação e conferências 28; perfilamento 7; medição da D-021 20 (contagem por `pytest --collect-only -q`, em que cada caso parametrizado conta como um teste).
- **Mapas:** regra → teste e parser → teste, com os nomes reais, em [`ARQUITETURA.md`](ARQUITETURA.md#4-da-regra-da-política-ao-código).
- **Estilo:** `ruff check .` sem alertas e `ruff format --check .` sem arquivos a reformatar.
- **Reprodutibilidade:** o SHA-256 do `predicoes.csv` é `f6be1dc0733aab91d09d66a400840c99652f5c19096f0353fe94877a1ef85fb0`. Com a alternativa A, ele repetiu ao refazer todo o pipeline a partir da base, no mesmo ambiente (sessão 14). A execução do zero numa cópia limpa fora do repositório (ambiente novo, base ligada por link) foi medida **antes da A**, com o SHA-256 anterior `94fdb195e59d4ee8f1ff6124bf80e06645e8ba4f78d09052b95f1f93de5470e1`: instalação, pipeline, `pytest` e `ruff` geraram um arquivo idêntico byte a byte, em 125 s e 132 s somando as etapas (sessões 9 e 10 do registro). Essa cópia limpa **não foi repetida** com o código novo.
- **README e arquitetura:** o [README](../README.md) leva do zero ao resultado; a [ARQUITETURA](ARQUITETURA.md) traz as alternativas descartadas (seção 6) e os pontos de intervenção humana (seção 7). Cada uma das 30 decisões (D-001 a D-029 e D-031; a D-030 está reservada) aparece na arquitetura.
- **Relatório de qualidade dos dados** ([`qualidade_dados.md`](qualidade_dados.md)): 73 códigos de defeito, cada um com descrição, número de casos e **tratamento**, conforme o código faz hoje.

  | Tratamento | O que significa | Códigos | Com casos na base |
  |---|---|---|---|
  | Corrigido | O valor é normalizado e usado; o original fica guardado | 19 | 18 |
  | Sinalizado | O valor fica como veio (ou nulo), com o código em `defeitos`; a busca e a decisão tratam | 38 | 17 |
  | Descartado | A linha não é registro, ou fica inelegível; nunca é enviada | 16 | 14 |

  Dos 73, 49 têm casos na base; os outros 24 existem para um dado novo não passar em silêncio. Três exemplos, todos mascarados:
  - **Corrigido:** nome com `&` sem escape em XML (422 registros): escapa-se antes de ler.
  - **Sinalizado:** pedido que cita o fornecedor com nome diferente do cadastro (811 pedidos): o nome fica como escrito, e a busca só aceita com as três condições da D-004 ou, se o nome continua ambíguo, pela alternativa A da D-021.
  - **Descartado:** registro XML cortado no meio do arquivo (3 registros): fica na tabela como incompleto e nunca é enviado.

## 4. Julgamento crítico no uso de IA

**Em palavras simples.** Usei duas ferramentas de IA e não aceitei tudo o que elas sugeriram. O [registro](REGISTRO_IA.md) mostra, sessão a sessão, o que a IA errou e eu corrigi, e o que ela recomendou e eu mudei ou recusei. O agente entregue não usa IA: ela foi ferramenta de desenvolvimento.

### 4.1 Ferramentas e divisão do trabalho

- **Claude (chat, em um Projeto):** planejamento, aprendizado e comunicação (sessão 1), a decisão sobre a entrega da resposta, a D-031 (sessão 11), e o visual do README, o nome do agente, o Gamma e a apresentação (sessão 17).
- **Claude Code (no repositório):** perfilamento, parsers, busca, motor de decisão, avaliação, `predicoes.csv` e documentação (sessões 2 a 10 e 12 a 16).
- **17 sessões registradas** (comando C9), cada uma com prompt resumido, o que foi produzido, o que foi aceito e o que foi rejeitado ou revisado.
- **Papel do autor:** aceitar ou rejeitar cada proposta, conferir os números no chat de forma independente e fazer os commits.

### 4.2 Erros da IA achados e corrigidos (documentados)

| Sessão | O que estava errado | Efeito | Correção |
|---|---|---|---|
| 2 | Terceira família de nomes de coluna do Excel não mapeada | Cerca de 10 mil registros com campos vazios | Mapeamento completado |
| 2 | Rodapés dos TXT contados como registros | 150.016 registros em vez de 150.000 | Rodapé fora da contagem; os rodapés passaram a conferir quantidade e soma |
| 3 | Nomes de arquivo comparados sem normalizar (NFD e NFC) | Só 94 dos 100 envios do gabarito eram achados | Com NFC, 100 de 100 |
| 3 | Centro de custo sem o prefixo `CC-` contado como inexistente | 463 códigos válidos contados como inválidos | Tratados como variante de grafia; os números da D-011 foram atualizados |
| 4 | Remetentes com acento no cabeçalho do e-mail | 331 e-mails pareciam ter nome diferente do cadastro | Leitura do cabeçalho corrigida |
| 6 | A regra pura quebrava com erro ao receber um centro desconhecido | Não ocorria no fluxo real; o teste que percorre todas as combinações achou | Regra corrigida |
| 8 | A validação do CSV deixava passar `nome.sobrenome` | Nome de solicitante poderia entrar no arquivo | Teste sintético acusou; validação corrigida |
| 10 | A arquitetura dizia que a área escrita no pedido "nem é lida" | Texto contradizia o código (que a lê e a marca, mas nunca a usa como permissão) | Texto corrigido |

Há outros no registro (por exemplo, nas sessões 4 e 5). Vários foram achados por teste ou por conferência de totais, o que mostra o valor de medir antes de aceitar.

### 4.3 Recomendações da IA rejeitadas ou alteradas pelo autor

| Onde | Proposta ou opção apresentada pela IA | O que o autor decidiu |
|---|---|---|
| Sessão 1 | Estimar o preço do plano a partir de fontes que divergiam | Conferiu o valor no checkout em vez de confiar na estimativa |
| Sessão 1 | Usar o resumo das regras que está no site do case | Passou a usar o arquivo da política, que tem detalhes que o resumo não tinha (folha, centro padrão do fornecedor, mesmo protocolo, quatro últimos dígitos) |
| Sessão 4, [D-015](DECISOES.md) | Usar a área escrita no pedido como permissão | Rejeitou: a área vem sempre do cadastro |
| Sessões 5, 13 e 14, [D-021](DECISOES.md) | A IA mediu duas alternativas (A e B) que afrouxam o nome aproximado e recuperariam envios | A autora adotou a A como segundo caminho, sob seis travas e com a condição de não apresentar o 200 de 200 como prova de acerto; a B não foi adotada. A volta à regra de antes ficou a uma flag |
| Sessão 6, [D-025](DECISOES.md) | Ler "time financeiro" como só quem recebe as escaladas | Pediu a leitura literal da política: a que envia menos |
| Sessão 7, [D-029](DECISOES.md) | Registrar a brecha da folha com centro errado como limite, com a regra geral só proposta | Decidiu aplicar a regra geral, que só restringe |

### 4.4 Custo

| Item | Valor | Origem |
|---|---|---|
| APIs de LLM | R$ 0,00 | O pipeline não usa SDK, chave nem variável de ambiente (as buscas que provam isso estão em [`CUSTO.md`](CUSTO.md), seção 1.1) |
| Assinatura Claude Pro (chat e Claude Code), contratada em 14/12/2026 | R$ 110,00, sem impostos | Valor informado pelo autor; não consultado em tabela de preços |
| GitHub, Python e bibliotecas | R$ 0,00 | Informado pelo autor; pacotes livres |

A **projeção de produção** é hipótese e está em [`CUSTO.md`](CUSTO.md), seção 2, com o que precisaria ser medido antes de qualquer valor. Nada foi medido em produção, e a revisão humana dos rascunhos não está custeada.

## 5. Comunicação com a banca

**Em palavras simples.** Parte da comunicação com o negócio já está no repositório: o README em linguagem direta, respostas curtas de modelo fixo e uma justificativa por linha. A apresentação em si é presencial e fica fora do repositório.

- **README para quem nunca viu o projeto:** o problema em poucas linhas, como rodar do zero, o que foi e o que não foi implementado, e os resultados medidos ([README](../README.md)).
- **Respostas de modelo fixo, de até 5 linhas.** Três exemplos **sintéticos**, gerados pelo próprio código com valores inventados:

  ```
  Olá! O comprovante do pagamento segue em anexo.
  Fornecedor: Empresa Exemplo Ltda
  Data: 05/10/2026 | Valor: R$ 1.234,56
  Qualquer dúvida, estou à disposição.
  ```

  ```
  Olá! Para localizar o comprovante certo, preciso de mais uma informação.
  Pode me informar a data ou o valor do pagamento?
  Assim que receber, dou andamento. Obrigado!
  ```

  ```
  Olá! Encaminhei o seu pedido ao time financeiro, que vai retornar.
  Obrigado!
  ```

  A pergunta diz só o que falta; a escalada tem sempre o mesmo texto, sem fornecedor, valor nem motivo ([D-027](DECISOES.md)).
- **Uma justificativa por linha** no `predicoes.csv`, em português simples. Nenhuma está vazia (7.800 de 7.800 preenchidas). Exemplo de forma, com o centro mascarado: "Regra 2: pagamento único; o solicitante é da área dona do centro de custo CC-XX-##."
- **Apresentação:** até 10 slides em 15 minutos, **presencial, fora do repositório**. Este relatório não a descreve nem estima horas economizadas: nenhuma hora foi medida.

## 6. Riscos, limites e próximos passos

**Riscos e limites**

1. **Acerto fora do treino desconhecido.** Não há gabarito para os 7.800, e os 200 foram consultados no desenvolvimento.
2. **Nome ambíguo (D-021).** A alternativa A foi adotada: 284 pedidos sem gabarito foram resolvidos (278 viraram envio, 6 seguem pergunta, nenhum virou escalada) e 5 continuam ambíguos. A confirmação usa data e valor extraídos do texto livre, e o teste de risco usa o nome certo, não um nome com erro. Os 284 trazem nota na justificativa, mas a fila de revisão do financeiro **não está implementada**.
3. **Pedidos sem comprovante.** 765 `escalar` dependem de a busca não achar o pagamento. Entre eles estão 99 pedidos com "ontem", que caem em "nenhum" porque os comprovantes vão até outubro e os pedidos são de novembro; o "dia corrido" não pôde ser validado ([D-017](DECISOES.md)). No gabarito, os 20 casos de "sem comprovante" foram acertados (20 de 20).
4. **Remetente não autenticado** e **revisão do financeiro não implementada** ([D-015](DECISOES.md), [D-031](DECISOES.md)).
5. **O `predicoes.csv` é público** e traz razão social, data e valor dos pagamentos enviados, protocolos e nomes de arquivo.
6. **Redações novas de pedido** podem cair em `pedir_informacao`.
7. **Status das decisões:** a D-021 está "Adotada", com uma hipótese a validar (que data e valor extraídos do texto confirmem o fornecedor certo também em pedidos reais). D-011, D-013, D-014, D-017, D-019 e D-022 estão como "Adotada" com uma hipótese ainda a validar (por exemplo, o "dia corrido" da D-017); o código as aplica.
8. **Python 3.11** é o mínimo declarado: a suíte de testes passou nele, em 3.12 e em 3.13 (Linux, clone limpo, sem a base, em 16/12/2026), mas o pipeline completo sobre a base só foi executado em 3.14.6. **Custo de produção e revisão humana** não foram medidos.

**O que eu faria a seguir**

1. Validar a alternativa A da D-021 com uma amostra de pedidos reais, conferindo à mão uma amostra dos 278 envios que antes eram perguntas.
2. Implementar a revisão do financeiro e a autenticação do remetente antes de qualquer envio automático ([D-031](DECISOES.md)).
3. Validar "ontem" com comprovantes mais recentes.
4. Medir, em pedidos reais, quantos ficam sem campo extraído, antes de considerar qualquer LLM ([`CUSTO.md`](CUSTO.md), seção 2.2).
5. Executar o pipeline completo sobre a base em Python 3.11 (a suíte de testes já passa nele).

## 7. Números de referência

Fonte única para a apresentação. "Doc." é o documento que afirma o número; "Cmd." é o comando, descrito abaixo. Os comandos rodam na raiz do repositório, com o ambiente ativado; C7 e C10 a C13 precisam do pipeline já rodado (e, portanto, da base em `data/raw/`); C14 precisa do repositório Git com a tag `regra-conservadora`.

| Número | Valor | Doc. | Cmd. |
|---|---|---|---|
| Pedidos na base; comprovantes e arquivos | 8.000; 150.000 e 175 | README | C10 |
| Linhas do `predicoes.csv` | 7.800 | README | C4 |
| `enviar` / `pedir_informacao` / `escalar` (percentuais) | 3.880 / 1.959 / 1.961 (49,7% / 25,1% / 25,1%); antes da A: 3.602 / 2.237 / 1.961 | README, `avaliacao.md` | C4 |
| SHA-256 do `predicoes.csv` | `f6be1dc0…f85fb0` (completo na seção 3); antes da A: `94fdb195…5470e1`, na tag `regra-conservadora` | README | C3; o de antes: `git show regra-conservadora:predicoes.csv \| shasum -a 256` |
| Acerto no gabarito (os 200 foram consultados; os 10 erros de antes motivaram a D-021; não estima os 7.800) | 200 de 200 (100,0%); antes da A: 190 de 200 (95,0%) | `avaliacao.md` | C7 |
| Matriz (enviar, pedir, escalar) | 100/0/0, 0/50/0, 0/0/50; antes: 90/10/0, 0/50/0, 0/0/50 | `avaliacao.md` | C7 |
| Revocação de `enviar`; precisão de `pedir_informacao` | 100 de 100 (100,0%); 50 de 50 (100,0%); antes: 90,0% e 83,3% | `avaliacao.md` | C7 |
| Erros graves / médios / leves | 0 / 0 / 0; antes da A: 0 / 10 / 0 | `avaliacao.md` | C7 |
| Limite superior (95%): 100 casos / 100 envios | 3,0% / 3,0%; antes: 3,0% / 3,3% (90 envios) | `avaliacao.md` | C7 |
| Ordens de precedência com ação diferente | 0 de 8.000 | `avaliacao.md` | C7 |
| Teste de estresse: pedidos, combinações, envios, violações | 5.179; 41.432; 5.119 (iguais aos esperados); 0; antes da A: 4.891; 39.128; 4.831 | `avaliacao.md` | C7 |
| Verificações das respostas / problemas | 12 / 0 | `avaliacao.md` | C7 |
| Respostas: máximo de linhas / com 5 ou mais dígitos seguidos | 4 / 0 | `avaliacao.md` (limite de 5 linhas) | C6 |
| Pedidos com "ontem" nos 7.800 / escalados pela regra 5 | 99 / 99 | `avaliacao.md`, seção 3; D-017 | C12 |
| Justificativas: Regra 1 / 2 / 3 / 5 / 6 / D-025 | 487 / 4.564 / 984 / 765 / 975 / 25; antes da A: 487 / 4.286 / 1.262 / 765 / 975 / 25 | README, D-025 | C5 |
| Escaladas: por permissão / sem comprovante / Finanças fora da folha / sem permissão para nenhum | 1.169 / 765 / 25 / 2 | README | C5 |
| Perguntas: vários pagamentos (inclui nome ainda ambíguo) / informação insuficiente | 984 / 975; antes da A: 1.262 / 975 | README | C5 |
| `protocolo` preenchido: `enviar` / `escalar` / perguntas (listas cortadas) | 3.880 / 1.169 / 984 (443); antes da A: 3.602 / 1.169 / 991 | D-028 | C6 |
| Nome ambíguo sem gabarito, depois da A: total / perguntas / escaladas / com um só candidato | 5 / 3 / 2 / 0 | D-021 | C11 |
| Nome ambíguo sem gabarito, na regra de antes da A: total / com um só pagamento compatível | 289 / 271 (287 perguntas e 2 escaladas, medido antes da A) | D-021 | C13 |
| Alternativas A e B da D-021: pedidos resolvidos; teste de risco (testados / com vizinho / erros de A e de B) | 284 e 110; 2.073 / 1.563 / 0 e 0 | D-021 | C13: reproduz |
| Efeito da A no `predicoes.csv`: linhas que mudaram a justificativa / de `pedir_informacao` para `enviar` / com a nota (`enviar` e `pedir_informacao`) | 284 / 278 / 284 (278 e 6) | D-021 | C14 |
| Pedidos com área declarada / com divergência | 5.000 / 0 | D-015 | C10 |
| Testes; estilo | 315 passam; `ruff check` limpo e `ruff format --check` sem arquivos a reformatar | README | C1, C2 |
| Códigos de defeito: corrigidos / sinalizados / descartados | 19 / 38 / 16 (total 73) | `qualidade_dados.md` | C8 |
| Sessões registradas | 17 | `REGISTRO_IA.md` | C9 |
| Execução do zero numa cópia limpa (soma das etapas), medida antes da A | 125 s e 132 s, mesmo SHA-256 (o anterior, `94fdb195…`); não repetida com a A | README, `REGISTRO_IA.md` | sessões 9 e 10 |
| Custo: API / assinatura (sem impostos) | R$ 0,00 / R$ 110,00 | `CUSTO.md` | valor informado pelo autor |

```bash
# C1  testes
pytest -q
# C2  estilo
ruff check . && ruff format --check .
# C3  SHA-256 do arquivo entregue
shasum -a 256 predicoes.csv
# C4  linhas e ações do predicoes.csv
python -c "import pandas as pd; p=pd.read_csv('predicoes.csv'); print(len(p)); print(p.acao.value_counts()); print((p.acao.value_counts(normalize=True)*100).round(1))"
# C5  regra de cada justificativa e subtipos
python -c "import pandas as pd; p=pd.read_csv('predicoes.csv'); p['regra']=p.justificativa.str.extract(r'^(Regra \d|Política, observações)')[0]; print(p.groupby(['regra','acao']).size()); j=p.justificativa; [print(t, j.str.contains(t).sum()) for t in ['nenhum comprovante corresponde','sem protocolo, incompleto ou inválido','pertence a ','folha só vai para RH ou Finanças','nenhum pagamento possível','corresponde a mais de um fornecedor']]"
# C6  respostas, protocolo e arquivo
python -c "import re, pandas as pd; p=pd.read_csv('predicoes.csv'); print(p.resposta_rascunho.map(lambda s: len(s.splitlines())).max()); print(p.resposta_rascunho.map(lambda s: bool(re.search(r'\d{5,}', re.sub(r'R\$ ?[\d.]+,\d{2}', 'x', re.sub(r'\b\d{2}/\d{2}/\d{4}\b', 'x', s))))).sum()); print(p.groupby('acao').protocolo.count(), p.groupby('acao').arquivo.count()); print(p.protocolo.str.endswith('...').sum())"
# C7  matriz, erros, estresse (regera data/processed/avaliacao.md; as mesmas tabelas estão em docs/avaliacao.md)
PYTHONPATH=src python -m nextai.avaliacao
# C8  tratamento dos defeitos
grep -E '^\| `' docs/qualidade_dados.md | grep -oE '\*\*(Corrigido|Sinalizado|Descartado)' | sort | uniq -c
# C9  sessões do registro
grep -c '^## 20' docs/REGISTRO_IA.md
# C10 base, pedidos e comprovantes (requer o pipeline rodado)
python -c "import pandas as pd; print(len(pd.read_parquet('data/processed/comprovantes.parquet')), len(pd.read_parquet('data/processed/pedidos.parquet'))); d=pd.read_parquet('data/processed/pedidos.parquet'); print(d.area_declarada.notna().sum(), d.area_divergente.eq(True).sum())"
# C11 nome ainda ambíguo, sem gabarito, depois da A (requer o pipeline rodado)
python -c "import pandas as pd; d=pd.read_parquet('data/processed/decisoes.parquet'); p=pd.read_csv('predicoes.csv'); s=d[d.id_pedido.isin(p.id_pedido)]; a=s[s['flags'].map(lambda f: 'fornecedor_ambiguo' in list(f))]; print(len(a), a.acao.value_counts().to_dict(), (a.protocolos_candidatos.map(len)==1).sum())"
# C12 pedidos com "ontem" nos 7.800 e a regra de cada um (requer o pipeline rodado)
python -c "import pandas as pd; pe=pd.read_parquet('data/processed/pedidos.parquet'); p=pd.read_csv('predicoes.csv'); r=pe[pe.defeitos.map(lambda v: 'data_relativa' in list(v))]; m=p.merge(r[['id_pedido']], on='id_pedido'); print(len(m)); print(m.justificativa.str[:7].value_counts())"
# C13 remede a D-021: nome ambíguo, alternativas A e B e teste de risco nas duas leituras; só agregados; sai com código 1 se algo diferir (requer o pipeline rodado)
PYTHONPATH=src python scripts/medir_nome_ambiguo.py
# C14 efeito da A: compara o predicoes.csv com o da tag regra-conservadora (requer o repositório Git)
python -c "import io, subprocess, pandas as pd; a=pd.read_csv(io.StringIO(subprocess.check_output(['git','show','regra-conservadora:predicoes.csv'],text=True)), dtype=str, keep_default_na=False); b=pd.read_csv('predicoes.csv', dtype=str, keep_default_na=False); m=a.merge(b,on='id_pedido',suffixes=('_antes','_depois')); print(len(m), (m.justificativa_antes!=m.justificativa_depois).sum()); print(m.groupby(['acao_antes','acao_depois']).size()); n=b.justificativa.str.contains('aproximado e confirmado por data e valor'); print(n.sum(), b[n].acao.value_counts().to_dict())"
```
