# Decisões e premissas do projeto

Este documento registra as decisões tomadas onde o enunciado do case era ambíguo ou omisso. O canal oficial para dúvidas era o e-mail do programa; nesta entrega optei por **não consultar o programa** e adotar premissas explícitas, para que cada uma possa ser revista pela banca. Cada decisão traz contexto, opções, escolha, justificativa e como reverter.

Status possíveis: **Adotada** (decidida), **Hipótese** (a validar com dados) e **Em aberto**.

---

## D-001. Nomes e grafia das colunas do `predicoes.csv`

- **Contexto:** o site do case lista as colunas com inicial maiúscula em algumas (`Id_pedido`, `Protocolo`, `Arquivo`, `Justificativa`) e diz seguir "o padrão do CSV de treino", que usa minúsculas (`id_pedido`, `acao`, `protocolo`, `arquivo`, `motivo`).
- **Opções:** (a) grafia literal do site; (b) minúsculas do CSV de treino.
- **Escolha:** (b) `id_pedido, acao, protocolo, arquivo, justificativa, resposta_rascunho`.
- **Justificativa:** o texto do site remete explicitamente ao padrão do treino; minúsculas também evitam erro em comparações sensíveis a maiúsculas. A coluna `justificativa` corresponde à `motivo` do treino.
- **Estilo do arquivo (tarefa 3.4):** UTF-8 sem BOM e aspas só quando necessário, como no treino. O fim de linha é LF, por escolha explícita; o treino usa CRLF.
- **Como reverter:** os nomes ficam em uma constante única no código; a troca é de uma linha. O fim de linha está em `gravar_csv` (`src/nextai/predicoes.py`).
- **Status:** Adotada.

## D-002. Quantidade de linhas do `predicoes.csv` (7.800 versus 8.000)

- **Contexto:** o README da base diz que todos os 8.000 pedidos devem ser processados; o site diz que o arquivo traz as predições dos 7.800 pedidos sem gabarito.
- **Escolha:** o agente **roda nos 8.000**, para ser medido nos 200 com gabarito; o `predicoes.csv` entregue contém **só os 7.800 sem gabarito**. O resultado dos 200 vai para `docs/avaliacao.md`.
- **Justificativa:** atende às duas instruções e entrega exatamente o que a avaliação compara.
- **Como reverter:** incluir os 200 no arquivo é um filtro a menos na etapa final.
- **Status:** Adotada.

## D-003. Prazo de envio do repositório

- **Contexto:** o prazo oficial é 14h do dia anterior à banca; a data da banca não foi confirmada com o programa.
- **Escolha:** adotar **16/12/2026, 12h** como prazo de envio, mais restritivo que o oficial caso a banca seja em 17/12 ou depois. Nenhum commit após o envio.
- **Status:** Adotada.

## D-004. O que significa "pagamento identificável" (erro de grafia e valor aproximado)

- **Contexto:** a regra 5 diz para não aproximar nem inventar um registro, mas o gabarito de treino manda enviar quando há "erro de grafia ou valor aproximado" e o pagamento ainda é identificável.
- **Hipótese:** tolerar variações de grafia e de valor **somente quando resultam em um único candidato plausível**. Dois ou mais candidatos: perguntar (regras 3 e 6). Nenhum candidato plausível: escalar (regra 5). A permissão (regras 1 e 2) é sempre verificada **antes** de enviar.
- **Erro de grafia no fornecedor (atualizado em 14/12/2026):** só envia se as três condições valerem juntas: (1) um único candidato; (2) margem clara de similaridade sobre o segundo melhor; (3) confirmação por data ou valor. Nome parecido, sozinho, nunca basta.
- **Segundo caminho (15/12/2026):** a regra acima segue como o **primeiro caminho**, sem mudança. Só quando ela deixa o nome ambíguo (mais de um nome parecido), a D-021 acrescenta a alternativa A como segundo caminho: exige data **e** valor e um único fornecedor do cadastro com um único pagamento assim.
- **Por que as três:** o perfilamento achou fornecedores diferentes (CNPJ diferente) com nomes de até 93 de similaridade (ver `qualidade_dados.md`, seção 5). Um limiar de similaridade sozinho não separa erro de grafia de outra empresa.
- **Validação:** medir nos 200 do gabarito; o limiar e a margem serão justificados pelos dados, sem ajustar caso a caso.
- **Como reverter:** as três condições ficam na busca do comprovante; retirar uma é uma mudança localizada, mas aumenta o risco de envio indevido.
- **Status:** Adotada. As três condições estão em vigor em `src/nextai/busca.py`, como primeiro caminho, e foram medidas no gabarito (0 erros graves). Limiar, margem, resultado e o segundo caminho (a alternativa A) estão na D-021.

## D-005. Ordem de precedência das regras

- **Contexto:** o enunciado não diz o que vale quando duas regras conflitam (por exemplo, falta informação e o solicitante também não tem permissão).
- **Ordem final (`base`):** a primeira regra que se aplica decide.
  1. Solicitante fora do cadastro: escalar.
  2. Área Finanças em pedido que não é de folha: escalar (D-025).
  3. Informação mínima insuficiente: perguntar (regra 6). Pedido de folha de quem não é de RH nem Finanças: escalar.
  4. Nenhum comprovante: escalar (regra 5).
  5. Vários pagamentos possíveis: perguntar (regra 3); sem permissão para nenhum deles: escalar.
  6. Um pagamento: sem permissão, escalar (regras 1 e 2); com permissão, enviar, sem dado bancário (regra 4).
- **Alternativa medida (`permissao_antes`):** antes de perguntar, escalar quem não tem permissão no centro de custo padrão do fornecedor identificado.
- **Medido (tarefa 3.3, antes da alternativa A da D-021):**
  - Nos 200 do gabarito, as duas ordens davam a mesma matriz: 190 acertos (95,0%), 0 erros graves, 10 médios, 0 leves.
  - Com 0 erros graves, o limite superior de 95% da taxa era 3,0% nos 100 casos que não deviam enviar e 3,3% nos 90 envios.
  - Nos 8.000, nenhuma ação diferia entre as ordens. No teste de estresse de permissão (39.128 combinações de pedido e área), 0 violações.
- **Medido de novo, com a alternativa A (D-021):** as duas ordens continuam iguais nos 200 (200 de 200, 0 erros graves, 0 médios, 0 leves) e nos 8.000 (0 ações diferentes). O limite superior de 95% é 3,0% nos 100 casos que não deviam enviar e nos 100 envios. No teste de estresse (5.179 pedidos × 8 áreas = 41.432 combinações), 0 violações. Os 200 foram consultados e os 10 erros que sobravam motivaram a D-021: isso não estima o acerto nos 7.800. A conclusão não muda: os dados não separam as duas ordens.
- **Justificativa:** os dados não separam as ordens, então a escolha é por princípio.
  - `base` só decide permissão sobre um pagamento identificado. A alternativa usa o centro padrão do fornecedor como substituto de um pagamento que ainda não se conhece.
  - A pergunta não lista pagamentos: perguntar antes de checar a permissão não revela nada.
  - É a ordem de partida do projeto, com uma regra a menos no caminho.
- **Custo:** `base` pode fazer uma pergunta a quem depois não poderá receber, o que dá uma rodada a mais. Nesta base isso não ocorre.
- **Como reverter:** `--ordem permissao_antes`, ou trocar o padrão em `src/nextai/decisao.py`.
- **Status:** Adotada.

## D-006. Tratamento da base como sensível

- **Contexto:** os dados são fictícios, mas o repositório é público.
- **Escolha:** a base fica só em `data/raw/`, fora do Git; testes usam dados sintéticos; nenhum dado bancário completo em saídas, logs ou documentação; mascaramento conforme a regra 4 (no máximo os 4 últimos dígitos; código de barras omitido).
- **Status:** Adotada.

## D-007. Uso de LLM

- **Escolha:** pipeline determinístico (parsers, normalização, busca e regras em código). LLM apenas como apoio na extração de campos de textos difíceis, se as regras não bastarem, com ganho e custo medidos.
- **Justificativa:** o erro mais grave (envio sem permissão) exige comportamento previsível e auditável.
- **Status:** Adotada.

## D-008. Ambiente

- **Contexto:** o ambiente local usa Python 3.14.6; o requisito é 3.11 ou maior.
- **Escolha:** manter 3.14; se algum pacote não instalar, usar Python 3.12 e registrar aqui.
- **Conferido em 16/12/2026:** em um clone limpo do GitHub, em Linux e sem a base, os 315 testes e o `ruff` passaram em Python 3.11, 3.12 e 3.13. O pipeline completo sobre a base só foi executado em 3.14.6.
- **Status:** Adotada.

## D-009. ETL determinístico com ML apenas como apoio

- **Contexto:** a ideia inicial era usar ML no pipeline; o erro mais grave é enviar a quem não tem permissão, e o gabarito tem só 200 exemplos.
- **Escolha:** ETL (extrair, transformar, carregar) determinístico e decisão final por regras. ML/LLM apenas para busca aproximada de fornecedores e extração de campos difíceis, com ganho e custo medidos. Um modelo de "segunda opinião" só poderia rebaixar enviar para perguntar ou escalar.
- **Justificativa:** auditabilidade, previsibilidade e zero envio indevido; pouco dado rotulado para treinar um classificador com segurança.
- **Como reverter:** substituir o motor de decisão por um modelo exigiria novo conjunto rotulado e validação dos envios indevidos.
- **Status:** Adotada.

## D-010. Registro sem protocolo nunca é enviado

- **Contexto:** 951 registros não têm protocolo utilizável (933 vazios e 18 cortados), e o `predicoes.csv` pede o protocolo do comprovante enviado.
- **Opções:** (a) enviar usando só o arquivo como referência; (b) nunca enviar e escalar.
- **Escolha:** (b). Quando o pagamento achado não tem protocolo, a ação é `escalar`.
- **Justificativa:** confirmado no gabarito de treino: 100 de 100 envios têm protocolo e arquivo. Sem protocolo, também não há como saber se dois registros são o mesmo pagamento (regra 3).
- **Como reverter:** retirar a condição de protocolo da elegibilidade do registro.
- **Status:** Adotada.

## D-011. Centro de custo inexistente

- **Contexto:** 1.494 registros trazem um código que não está no cadastro (a primeira contagem, 1.957, incluía 463 códigos válidos escritos sem o prefixo `CC-`, hoje tratados como variante de grafia). A regra 2 só diz o que fazer quando o centro de custo está ausente.
- **Opções:** (a) escalar sempre; (b) tratar como ausente; (c) tratar como ausente só com o fornecedor identificado com segurança.
- **Escolha:** (c). O código é tratado como ausente e vale o centro padrão do fornecedor **somente se o fornecedor for identificado por CNPJ exato**; senão, `escalar`.
- **Justificativa:** o centro de custo define quem pode receber o comprovante. Identificar o fornecedor por nome abriria caminho para envio indevido.
- **Alcance:** em 1.437 o CNPJ está escrito corretamente e é do cadastro; em 10, só depois de corrigir espaço ou letra O; 32 não têm CNPJ utilizável; 15 são de fornecedor fora do cadastro.
- **CNPJ corrigido (definido na 3.2):** por enquanto **não** conta como exato (espaço, letra O, incompleto ou formato diferente). Nos 8.000 pedidos, nenhuma escalada se deve a centro em dúvida, então a escolha não muda o resultado hoje.
- **Como reverter:** trocar o tratamento na regra 2 para `escalar` sempre.
- **Status:** Adotada (hipótese a validar: nenhuma escalada dos 8.000 pedidos se deve a centro em dúvida, então os dados não exercitam esta escolha).

## D-012. Fornecedor fora do cadastro e registro sem centro de custo

- **Contexto:** há 18 CNPJs fora da aba `fornecedores`. Para eles não existe centro de custo padrão.
- **Opções:** (a) inferir pelo nome parecido; (b) escalar.
- **Escolha:** (b). Fornecedor fora do cadastro e registro sem centro de custo: `escalar`.
- **Justificativa:** sem centro de custo não há como checar a permissão. Na dúvida, nunca enviar.
- **Como reverter:** incluir o fornecedor no cadastro, com o centro padrão, resolve sem mudar o código.
- **Status:** Adotada.

## D-013. Valor negativo ou zero

- **Contexto:** 454 registros têm valor negativo e 323 têm valor zero. O dicionário não diz se são estornos válidos.
- **Opções:** (a) tratar como comprovante válido; (b) tratar como inválido.
- **Escolha:** (b). O registro é inválido e não pode ser enviado.
- **Justificativa:** um comprovante de pagamento deveria ter valor positivo; se for estorno, cabe ao financeiro avaliar.
- **Como reverter:** retirar a condição de valor da elegibilidade do registro.
- **Status:** Adotada (hipótese a validar com o financeiro: o dicionário não diz se os valores negativos ou zero são estornos válidos).

## D-014. Dados incompletos: o que não é enviado

- **Contexto:** o pedido é que registros incompletos ou truncados nunca sejam enviados. Há também registros estruturalmente inteiros, mas sem data ou sem valor. Dos 146.439 pagamentos (protocolos) com algum registro elegível, 2.846 ficam sem data ou sem valor mesmo olhando todas as cópias (1.733 sem data, 1.129 sem valor).
- **Opções:** (a) enviar mesmo sem data ou valor; (b) bloquear, na extração, todo registro sem data ou sem valor; (c) bloquear, na decisão, o pagamento sem data ou sem valor em todas as cópias.
- **Escolha:** (c). Pagamento sem data ou sem valor em todas as cópias não é enviado: `escalar`. Data inválida conta como ausente. Na extração, o registro continua bloqueado só se for truncado ou cortado, não tiver protocolo (D-010) ou tiver valor negativo ou zero (D-013).
- **Justificativa:** a resposta deve citar fornecedor, data e valor, e na dúvida não se envia. O bloqueio é por pagamento porque uma cópia do mesmo protocolo pode completar a outra.
- **Validação (a fazer):** medir no gabarito com o motor de decisão. Até aqui, os 100 envios têm data e valor, o que é compatível com a regra, mas é evidência fraca: só cerca de 2% dos pagamentos são atingidos.
- **Implementação:** na busca (`Pagamento.escolhido`, em `src/nextai/busca.py`), com teste próprio: o pagamento sem data ou sem valor aparece como candidato, mas nunca é o escolhido. A coluna `elegivel_envio` não aplica esta regra.
- **Como reverter:** retirar a condição do motor de decisão.
- **Status:** Adotada (hipótese a validar no gabarito).

## D-015. Quem é o solicitante e qual é a sua área

- **Contexto:** a área define a permissão. Ela aparece na coluna `area` do CSV e na assinatura dos e-mails, onde qualquer um pode escrever qualquer coisa.
- **Opções:** (a) usar a área escrita no pedido; (b) usar o cadastro, identificando por e-mail, id_slack ou nome.
- **Escolha:** (b). E-mail ou id_slack mandam. O nome só identifica quando o pedido não tem nenhum dos dois, e só se bater com uma única pessoa. **Um e-mail ou id desconhecido não cai para o nome.** A área declarada é guardada apenas para contar divergências.
- **Justificativa:** evita que alguém de fora herde a permissão de um colega assinando com o nome dele.
- **Medido:** os 8.000 pedidos são identificados por e-mail ou id_slack; nos 5.000 com área declarada, 0 divergências. A proteção só é exercitada pelos testes, porque a base não tem caso divergente.
- **Como reverter:** a regra está em `src/nextai/pedidos/solicitante.py`.
- **Status:** Adotada.

## D-016. Data sem ano ("16/10", "5 de janeiro", "em março")

- **Contexto:** 3.976 pedidos citam dia ou mês sem o ano.
- **Opções:** (a) sempre o ano do pedido; (b) a ocorrência mais recente que não passa da data do pedido; (c) deixar sem data.
- **Escolha:** (b). Ordem brasileira, dia/mês. Um dia ou mês posterior ao do pedido vai para o ano anterior.
- **Justificativa:** comprovante é de pagamento já feito. Os pedidos são de novembro de 2026, e nenhum caso precisou recuar um ano.
- **Medido (pedidos sem gabarito):** em 1.642 pedidos com dia sem ano, fornecedor e valor exatos e um único pagamento, o mês inferido é o do pagamento em todos.
- **Como reverter:** trocar a inferência em `_interpretar`, em `src/nextai/pedidos/extracao.py`.
- **Status:** Adotada.

## D-017. Datas relativas e fuso

- **Contexto:** "ontem" depende do dia do pedido. O Slack traz o horário em epoch, sem fuso.
- **Opções:** dia corrido ou dia útil; UTC ou horário de São Paulo.
- **Escolha:** "ontem" é o dia corrido anterior à data do pedido (também "hoje" e "anteontem", que não aparecem na base). Todos os horários são convertidos para `America/Sao_Paulo`. Outras expressões relativas ("semana passada", "sexta passada", "dia 16") ficam sem data e marcadas.
- **Justificativa:** em São Paulo, os horários do Slack caem no mesmo expediente (8h a 17h) do CSV e do e-mail; em UTC, não.
- **Limite:** não foi possível validar "dia corrido" contra os comprovantes: eles vão até outubro de 2026 e os pedidos são de novembro. Há 17 pedidos com "ontem" feitos numa segunda-feira (sem contar o treino).
- **Como reverter:** `DIAS_ATRAS` em `extracao.py` e `FUSO` em `pedidos/comum.py`.
- **Status:** Adotada (hipótese não validada: "dia corrido" não pôde ser conferido contra os comprovantes, que vão até outubro de 2026).

## D-018. Mês citado vira período, e é o mês do pagamento

- **Contexto:** "referente a março", "de maio", "folha de 07/2026" não apontam um dia. "Referente" e competência da folha poderiam indicar um mês diferente do pagamento.
- **Opções:** (a) mês do pagamento; (b) mês de competência, com pagamento no mês seguinte.
- **Escolha:** (a). O mês vira a faixa do primeiro ao último dia; `data_mencionada` fica nula.
- **Medido (pedidos sem gabarito):** 487 de 487 pedidos de folha com valor exato foram pagos no mês citado. Nos 971 pedidos só com o mês e fornecedor cadastrado, o fornecedor tem pagamento no mês em todos.
- **Como reverter:** alargar a faixa para o mês seguinte, na busca.
- **Status:** Adotada.

## D-019. Valor aproximado vira faixa

- **Contexto:** "uns R$ 15,4 mil", "cerca de R$ 2,2 mil".
- **Opções:** (a) tratar como exato; (b) percentual fixo (por exemplo, ±5%); (c) meia unidade do último dígito escrito (arredondamento); (d) uma unidade inteira (cobre também truncamento).
- **Escolha:** (c). "15,4 mil" vira de 15.350 a 15.450. É aproximado o valor com "uns", "cerca de" e similares, ou escrito em "mil". `valor_mencionado` fica nulo; só `_min` e `_max` são preenchidos.
- **Medido (pedidos sem gabarito):** nos 67 pedidos com fornecedor cadastrado, dia exato e um único pagamento dele no dia, a diferença ficou entre -0,44 e +0,49 da unidade escrita.
- **Justificativa:** a faixa mais estreita que cobre os dados reduz o risco de um pagamento errado parecer o único candidato.
- **Como reverter:** uma linha em `extrair_valores`.
- **Status:** Adotada (hipótese a validar no gabarito).

## D-020. Fornecedor mencionado: o que está escrito, sem resolver quem é

- **Contexto:** o nome pode vir completo, sem o sufixo, com erro de grafia, ou não existir.
- **Opções:** (a) casar com o cadastro já na extração; (b) guardar o texto escrito e deixar a identificação para a busca.
- **Escolha:** (b). A extração pega o nome que começa com maiúscula depois de "da", "para", "pra" ou "fornecedor". Quando não bate exatamente com o cadastro, o pedido recebe `fornecedor_nao_exato_no_cadastro`. Duas menções diferentes do mesmo campo (fornecedor, data ou valor) deixam o campo nulo.
- **Justificativa:** escolher o fornecedor é decidir, e tem risco de envio indevido (D-004).
- **Limite:** nome escrito todo em minúsculas não é extraído (fica marcado). A base não tem esse caso.
- **Como reverter:** `RE_FORNECEDOR` em `extracao.py`.
- **Status:** Adotada.

## D-021. Nome aproximado: limiar, margem, nome ambíguo e a alternativa A

- **Contexto:** a tarefa da busca pede candidato único com similaridade 85 ou mais, margem clara sobre o segundo e confirmação por data ou valor (D-004). Faltava definir a margem e o que fazer com o nome ambíguo. Depois de medir o custo da regra e duas alternativas, a autora adotou a alternativa A como segundo caminho (abaixo).
- **Primeiro caminho (a regra de antes, sem mudança):**
  - Margem de **10 pontos** (rapidfuzz `ratio`), que em nomes de 20 letras equivale a umas duas letras trocadas.
  - Concorrem os nomes do cadastro e os nomes pagos fora dele. Um nome de fora nunca é aceito como aproximado.
  - Nome ambíguo com algum pagamento compatível: `multiplos`, mesmo com um só candidato, com a flag `fornecedor_ambiguo`. Sem nenhum: `nenhum`. A resposta deve pedir a razão social completa ou o CNPJ, não a data.
  - Folha: o fornecedor é o do cadastro com centro de custo padrão `CC-RH-02`. Folha junto com o nome de outro fornecedor é ambíguo.
- **Segundo caminho: alternativa A (adotada em 15/12/2026):**
  - Só entra quando o primeiro caminho deixa o nome `ambiguo` e o pedido não é de folha. Quem já era exato, aceito, não achado ou sem nome nunca muda de resolução.
  - Entre os nomes do universo com similaridade de 85 ou mais, aceita-se se exatamente um deles tem pagamento com data **e** valor compatíveis, se esse fornecedor está no cadastro e se tem um único pagamento assim. Um nome pago fora do cadastro conta como concorrente quando tem um pagamento assim, mas nunca é aceito. `LIMIAR_NOME` e `MARGEM_NOME` não mudaram.
  - A resolução vira `aproximado`, com a flag `fornecedor_aproximado_por_data_e_valor`. A justificativa recebe ao fim "Nome do fornecedor aproximado e confirmado por data e valor." e mantém o prefixo "Regra N:".
  - A permissão (regras 1 e 2, D-025, D-029) é checada depois, sobre o pagamento achado. A resposta cita o fornecedor do cadastro, nunca o nome escrito no pedido.
- **Medido (pedidos sem gabarito e cadastro):** 1.299 das 1.805 empresas têm outra diferente com similaridade 85 ou mais (515 com 90 ou mais; máximo 95,8). Das menções não exatas com um único nome acima de 85 (147), só 2 têm margem menor que 10: quem filtra é a exigência de nome único, e a margem é uma segunda trava.
- **Custo da regra de antes:** 289 pedidos sem gabarito ficavam `ambiguo` (271 deles com um único pagamento compatível). Nos 200 com gabarito, eram os 10 envios que a busca não achava.
- **Alternativas medidas** (reproduzíveis pelo comando C13, `scripts/medir_nome_ambiguo.py`, descrito no relatório técnico):
  - (A) entre os nomes com 85 ou mais, aceitar quando só um tem pagamento com **data e valor** compatíveis: resolve 284 pedidos sem gabarito. **Adotada.**
  - (B) exigir data e valor e manter a margem de 10, permitindo outros nomes acima de 85: resolveria 110. **Não adotada.**
  - A regra de antes, sozinha, sem segundo caminho: deixava os 289 e os 10 do gabarito como pergunta. **Não ficou como única.**
  - Teste de risco: em 2.073 pedidos sem gabarito com nome exato, data, valor e um único pagamento com os dois, retirei o fornecedor certo. Em 1.563 há vizinho com 85 ou mais, e nenhum pagamento errado foi escolhido (0 casos), nem pela busca real, com a A, nem pela A e pela B reimplementadas no script. Numa leitura anterior do teste, mais próxima da redação (pagamento único pelo status da busca, dia exato): 2.071 pedidos, 1.561 com vizinho e também 0. É uma estimativa: usa o nome certo, não um nome com erro, e 0 em 1.563 não prova risco zero.
- **Travas da adoção (todas passaram):** gabarito com 0 erros graves; estresse de permissão com 0 violações; teste de risco com 0 pagamentos errados pela busca real nas duas leituras; só mudaram pedidos entre os ambíguos de antes (nenhuma coluna da busca mudou nos outros 7.701 pedidos, e nenhuma ação mudou fora deles); 12 verificações de resposta com 0 problemas; ordens de precedência iguais nos 8.000; `predicoes.csv` validado; `pytest` e `ruff` limpos.
- **Efeito medido:** dos 284 pedidos sem gabarito que a A resolveu, 278 passaram de `pedir_informacao` para `enviar` (regra 2), 6 continuam `pedir_informacao` (regra 3, por haver outro pagamento possível) e **0 viraram `escalar`**. O `predicoes.csv` foi de 3.602 / 2.237 / 1.961 para 3.880 / 1.959 / 1.961 (`enviar` / `pedir_informacao` / `escalar`). Continuam ambíguos 5 pedidos sem gabarito (3 perguntas e 2 escaladas). No gabarito, os 10 envios que faltavam passaram a ser enviados (de 190 para 200 de 200). **Ressalva:** os 200 foram consultados durante o desenvolvimento e os 10 erros motivaram esta decisão; isso não estima o acerto nos 7.800.
- **Riscos e limites:**
  - A confirmação usa data e valor extraídos do texto livre; uma extração errada de um dos dois pode confirmar o fornecedor errado.
  - A envia 278 comprovantes que antes eram perguntas. Os 284 pedidos têm a nota na justificativa, para conferência prioritária do financeiro (a revisão do financeiro não está implementada: D-031).
  - Um concorrente pago fora do cadastro só impede a A se tem um pagamento com data e valor iguais.
  - O nome que só bate exatamente com um fornecedor fora do cadastro não é "exato", porque a regra fala em razão social do cadastro. Nenhum dos 8.000 pedidos cai nesse caso.
- **Como reverter:** `alternativa_a=False` em `resolver_fornecedor` (`src/nextai/busca.py`) devolve a regra de antes; depois, regerar o pipeline e o `predicoes.csv`. A tag `regra-conservadora` (commit `80bdcfc`) guarda o código e o `predicoes.csv` anteriores, cujo SHA-256 é `94fdb195e59d4ee8f1ff6124bf80e06645e8ba4f78d09052b95f1f93de5470e1`. Limiar e margem: `LIMIAR_NOME` e `MARGEM_NOME`.
- **Status:** Adotada (hipótese a validar: que data e valor extraídos do texto confirmem o fornecedor certo também nos pedidos reais; a medida de risco usa o nome certo).

## D-022. O que é um pagamento compatível com o pedido

- **Contexto:** alguns pagamentos não têm data ou valor em nenhuma cópia; eles podem ou não ser o que o pedido descreve.
- **Escolha:**
  - Compatível: nada contradiz e ao menos a data ou o valor confere.
  - Em pedido **sem valor** (só dia ou mês), o pagamento sem data conta como possível: impede que outro seja tratado como único. Sozinho, não vale como achado (`nenhum`).
  - Em pedido com valor, o pagamento sem valor não conta: o valor exato é uma evidência muito mais forte que o mês.
- **Justificativa:** um mês não distingue pagamentos; na dúvida, perguntar (regra 3).
- **Medido:** 5 pedidos sem gabarito deixam de ser `unico`. Nas listas de vários pagamentos do gabarito, a conferência cai de 20 para 16 de 25, porque o gabarito não lista pagamentos sem data; a ação esperada não muda (perguntar).
- **Limite:** em pedido só com o valor, um pagamento sem valor do mesmo fornecedor é ignorado. Contá-lo tiraria o `unico` de cerca de 900 pedidos.
- **Como reverter:** função `compativel`, em `src/nextai/busca.py`.
- **Status:** Adotada (hipótese a validar: o gabarito não lista pagamentos sem data, e a ação esperada não muda nas listas do gabarito).

## D-023. Data no futuro conta como data ausente

- **Contexto:** 313 registros têm data posterior à data de referência (163 em 2027 e 150 em 2062), provavelmente erro de digitação do ano. O perfilamento só os sinalizava.
- **Escolha:** na busca, a data no futuro conta como ausente: outra cópia pode completá-la e, sem isso, o pagamento não é enviado (D-014).
- **Justificativa:** um comprovante não pode ser de um pagamento futuro, e a resposta citaria a data errada.
- **Origem:** notado ao analisar um desacordo com o gabarito; a regra é geral. Nenhum `unico` atual escolhia um desses registros.
- **Limite:** as 151 datas de 2016 também parecem erro de digitação, mas são datas possíveis e ficam como estão.
- **Como reverter:** retirar `_sem_data_impossivel`, em `src/nextai/busca.py`.
- **Status:** Adotada.

## D-024. O que significa `restrito` no centro de custo

- **Contexto:** a aba `centros_de_custo` tem a coluna `restrito`. A política e o dicionário de layouts não a explicam. Dos 54 centros, 53 têm "não" e só o `CC-RH-02` (folha) tem "sim (RH e Finanças)".
- **Opções:** (a) ignorar a coluna e usar a regra 1 fixa no código; (b) ler a coluna como a lista de áreas autorizadas.
- **Escolha:** (b), sempre no sentido de restringir. Na folha, vale a regra 1 (RH e Finanças) cruzada com a lista do cadastro. Em outro centro restrito, só a área dona que também esteja na lista. "sim" sem lista, ou texto não reconhecido: ninguém recebe.
- **Justificativa:** para os dados atuais o efeito é o mesmo da regra 1; se o cadastro ganhar outro centro restrito, o erro possível é escalar demais, não enviar demais.
- **Como reverter:** `areas_permitidas`, em `src/nextai/politica.py`.
- **Status:** Adotada.

## D-025. Quando há dúvida sobre a permissão, escalar

- **Contexto:** a tarefa manda escalar em qualquer dúvida; faltava dizer quais são.
- **Escolha:** escala quando:
  - o solicitante não está no cadastro (em qualquer status, mesmo os que perguntariam);
  - o centro de custo não é conhecido (D-011, D-012);
  - outra cópia do mesmo pagamento informa um centro diferente;
  - o registro escolhido pela busca não está mais na tabela, ou falta data, valor ou razão social.
- **Área:** identificada de novo a partir do cadastro (D-015); a área escrita no pedido nem é lida.
- **Finanças:** a política diz: "O time financeiro não é solicitante neste exercício, exceto no caso da folha (regra 1)". Leitura **literal**: pedido da área Finanças que não seja de folha escala, em qualquer status de busca e nas duas ordens.
  - É de folha o pedido que fala em folha ou cujo pagamento (todos os candidatos) é do `CC-RH-02`.
  - A regra (`financas_so_na_folha`) vem logo depois de "solicitante fora do cadastro", antes de qualquer pergunta.
  - A leitura anterior (o "time financeiro" seria só quem recebe as escaladas, e a área Finanças seguiria a regra 2) foi descartada: a literal é a que envia menos.
  - **Consequência:** comprovantes dos centros de custo de Finanças não são enviados a ninguém pelo agente; vão sempre para o financeiro.
  - **Medido:** 0 ações mudam nos 8.000. Os 25 pedidos de Finanças fora da folha já escalavam por não terem comprovante; só a justificativa deles muda.
- **Como reverter:** retirar `financas_so_na_folha` de `BARRADOS`, em `src/nextai/decisao.py`. As demais dúvidas ficam em `centro_do_pagamento` e nas regras de `src/nextai/politica.py`.
- **Status:** Adotada.

## D-026. Vários pagamentos possíveis: perguntar ou escalar

- **Escolha:**
  - Sem permissão para **nenhum** candidato: escalar. Com permissão para algum: perguntar.
  - Perguntar só o que o pedido não disse: a data, o valor exato, ou um dos dois.
  - Nome de fornecedor ambíguo: pedir a razão social completa ou o CNPJ, não a data.
  - Pedido que já traz data e valor exatos, ou candidatos todos sem protocolo: escalar, porque não há o que perguntar.
- **Justificativa:** a pergunta não lista pagamentos, então não revela nada a quem depois não puder receber.
- **Medido:** dos 1.011 pedidos com vários candidatos, 1.009 perguntam e 2 escalam (antes da alternativa A da D-021: 1.299, 1.297 e 2).
- **Como reverter:** `regra_3_mais_de_um_pagamento` e `falta_no_pedido`, em `src/nextai/politica.py`.
- **Status:** Adotada.

## D-027. Texto das respostas e guarda de segurança

- **Escolha:**
  - Três modelos fixos, sem LLM. A escalada tem sempre o mesmo texto, sem fornecedor, valor nem motivo.
  - O envio cita a razão social do cadastro, a data e o valor; nenhuma coluna bancária é lida.
  - Guarda final: mais de 5 linhas, ou mais de 4 dígitos seguidos (tirando datas e valores em reais), troca a resposta pela escalada padrão.
- **Justificativa:** o texto fixo não vaza o que o modelo não recebe; a guarda cobre um dado inesperado, por exemplo uma conta escrita no nome do fornecedor.
- **Limite:** a guarda reconhece números. Não reconhece dado sensível escrito de outra forma.
- **Como reverter:** `src/nextai/mascaramento.py`.
- **Status:** Adotada.

## D-028. `protocolo` e `arquivo` por ação

- **Contexto:** no treino, o gabarito preenche esses campos também em escaladas e, em perguntas, lista protocolos. O enunciado manda seguir o padrão do CSV de treino.
- **Formato observado no treino (só a forma):** listas separadas por ` | `, em ordem crescente e cortadas em 6 itens com ` | ...`; `arquivo` sempre vazio em perguntas; escaladas com os dois campos ou com nenhum; listas só quando há pagamentos diferentes (2 ou mais).
- **Opções:** (a) preencher só em `enviar`; (b) seguir o treino.
- **Escolha:** (b) no `predicoes.csv`. O `decisoes.parquet` continua preenchendo só em `enviar`.

  | ação e situação | `protocolo` | `arquivo` |
  |---|---|---|
  | `enviar` | o do pagamento | o do pagamento |
  | `escalar` por falta de permissão, pagamento identificado | o identificado | o identificado |
  | `pedir_informacao` com 2 ou mais candidatos | os candidatos | vazio |
  | demais | vazio | vazio |

- **Casos que o treino não mostra (ficam vazios):** pergunta com um só candidato; escalada sem permissão para nenhum de vários candidatos; escalada por resposta reprovada pela guarda.
- **Justificativa:** a entrega segue o padrão pedido, e o financeiro vê qual pagamento motivou a escalada sem refazer a busca. A coluna `acao` é a única que autoriza envio.
- **Medido nos 7.800:** `protocolo` preenchido em 3.880 `enviar`, 1.169 `escalar` e 984 perguntas (443 com lista cortada). Antes da alternativa A da D-021 eram 3.602, 1.169 e 991, e 271 perguntas por vários pagamentos tinham um só candidato e ficavam vazias; com a A, nenhuma pergunta por vários pagamentos fica sem `protocolo`.
- **Risco:** um sistema que anexe o arquivo sempre que houver nome de arquivo mandaria comprovante a quem não tem permissão. Quem consumir o CSV deve filtrar `acao = enviar`.
- **Como reverter:** `python -m nextai.predicoes --formato estrito` preenche os dois só em `enviar`; para mudar o padrão, o `default` de `--formato` em `src/nextai/predicoes.py`.
- **Status:** Adotada.

## D-029. Centro de custo escrito diferente do padrão do fornecedor

- **Contexto:** a permissão seguia o centro escrito no pagamento. Um centro errado mandaria o comprovante, inclusive de folha, para outra área. A avaliação (3.3) confirmou o caso com dado inventado.
- **Opções:** (a) só registrar como limite; (b) tratar como folha todo pagamento do fornecedor da folha; (c) escalar qualquer divergência entre o centro escrito e o padrão, e também (b).
- **Escolha:** (c), nas duas ordens.
  - No pagamento único, centro escrito diferente do padrão do fornecedor identificado: `escalar`, regra 2. Fornecedor sem padrão no cadastro também escala.
  - Todo pagamento do fornecedor cujo padrão é `CC-RH-02` conta como folha, inclusive nos candidatos de `multiplos`.
  - Centro ausente ou inexistente não é divergência: continua valendo a D-011.
- **Justificativa:** na dúvida, não enviar. A regra é geral e só restringe.
- **Medido:** 0 ações mudam nos 8.000 e 0 erros graves no gabarito. Na base, os 4.891 pagamentos escolhidos (antes da alternativa A) trazem o centro padrão, e os 1.805 fornecedores têm padrão. Medido de novo com a alternativa A (D-021, 5.179 pagamentos escolhidos): nenhuma das 8.000 decisões escala por centro diferente do padrão.
- **Custo:** em uma base com rateio, um pagamento legítimo de outro centro passaria a ir para o financeiro.
- **Limite:** não percebe erro no cadastro, nem pagamento da folha gravado com o CNPJ de outra empresa.
- **Onde entra:** no passo 6 da ordem da D-005. Complementa a D-025.
- **Como reverter:** retirar `centro_difere_do_padrao` de `POR_STATUS`, em `src/nextai/decisao.py`, e o trecho da folha em `centro_do_pagamento`.
- **Status:** Adotada.

> Nota: a numeração D-030 está reservada para o app Streamlit (extra), que ainda não foi decidido.

## D-031. Entrega da resposta ao solicitante

- **Contexto:** o case pede, para cada pedido, a decisão e um rascunho de resposta (`predicoes.csv`). Não diz por qual canal a resposta chega ao solicitante. Os pedidos vêm por três origens (`csv`, `slack`, `email`), e o código guarda a origem de cada um.
- **Opções:** (a) o agente envia a resposta sozinho, pelo canal de origem; (b) o agente só entrega a decisão e o rascunho, e o time financeiro revisa antes de qualquer envio; (c) responder dentro do arquivo de pedidos (a planilha).
- **Escolha:** (b). Nenhum envio nem integração foi implementado.
- **Justificativa:** o remetente não é autenticado (D-015) e enviar a quem não tem permissão é o erro mais grave. A revisão humana antes do envio cobre o que as regras não veem. E o arquivo de pedidos só é lido: não tem coluna de resposta nem número de chamado.
- **O que cada origem traz** (só os nomes dos campos, sem conteúdo):
  - E-mail: remetente e identificador da mensagem. Daria para responder ao próprio e-mail.
  - Slack: id do usuário e horário da mensagem, sem o canal. Daria para mandar mensagem direta ao usuário; responder na conversa original exigiria o canal, que a exportação não traz.
  - CSV: nome, e-mail, área e texto, sem número de chamado. Não há canal; a saída natural é um e-mail ao endereço da linha.
- **Desenho de produção (hipótese, não construído):** o agente gera a decisão e o rascunho; o financeiro revisa numa fila; só depois um módulo de envio entrega pelo canal de origem, ou por e-mail para todas as origens, o que é mais simples.
- **Revisão prioritária (recomendação, não implementada):** os 284 pedidos que a alternativa A da D-021 resolveu trazem na justificativa a nota "Nome do fornecedor aproximado e confirmado por data e valor."; a fila de revisão deveria colocá-los na frente, em especial os 278 que viraram `enviar`.
- **Limite:** o `predicoes.csv` não tem coluna de origem nem de destino, porque as colunas seguem o case (D-001). A origem de cada pedido fica nas tabelas internas de `data/processed/`, fora do Git.
- **Onde entra:** pontos de intervenção humana (ARQUITETURA, seção 7); fora de escopo no README; "envio das mensagens" sem custo no `CUSTO.md`.
- **Como reverter:** se um dia houver envio automático, exigir antes a autenticação do remetente e registrar a mudança como nova decisão.
- **Status:** Adotada (o escopo); o desenho de produção é hipótese.
