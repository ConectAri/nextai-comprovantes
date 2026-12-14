# Decisões e premissas do projeto

Este documento registra as decisões tomadas onde o enunciado do case era ambíguo ou omisso. O canal oficial para dúvidas era o e-mail do programa; nesta entrega optei por **não consultar o programa** e adotar premissas explícitas, para que cada uma possa ser revista pela banca. Cada decisão traz contexto, opções, escolha, justificativa e como reverter.

Status possíveis: **Adotada** (decidida), **Hipótese** (a validar com dados) e **Em aberto**.

---

## D-001. Nomes e grafia das colunas do `predicoes.csv`

- **Contexto:** o site do case lista as colunas com inicial maiúscula em algumas (`Id_pedido`, `Protocolo`, `Arquivo`, `Justificativa`) e diz seguir "o padrão do CSV de treino", que usa minúsculas (`id_pedido`, `acao`, `protocolo`, `arquivo`, `motivo`).
- **Opções:** (a) grafia literal do site; (b) minúsculas do CSV de treino.
- **Escolha:** (b) `id_pedido, acao, protocolo, arquivo, justificativa, resposta_rascunho`.
- **Justificativa:** o texto do site remete explicitamente ao padrão do treino; minúsculas também evitam erro em comparações sensíveis a maiúsculas. A coluna `justificativa` corresponde à `motivo` do treino.
- **Como reverter:** os nomes ficam em uma constante única no código; a troca é de uma linha.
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
- **Por que as três:** o perfilamento achou fornecedores diferentes (CNPJ diferente) com nomes de até 93 de similaridade (ver `qualidade_dados.md`, seção 5). Um limiar de similaridade sozinho não separa erro de grafia de outra empresa.
- **Validação:** medir nos 200 do gabarito; o limiar e a margem serão justificados pelos dados, sem ajustar caso a caso.
- **Como reverter:** as três condições ficam na busca do comprovante; retirar uma é uma mudança localizada, mas aumenta o risco de envio indevido.
- **Status:** Hipótese.

## D-005. Ordem de precedência das regras

- **Contexto:** o enunciado não diz o que vale quando duas regras conflitam (por exemplo, falta informação e o solicitante também não tem permissão).
- **Ponto de partida:** informação mínima, depois busca (nenhum resultado escala; dois ou mais pergunta), depois permissão (sem permissão escala), depois enviar com dados bancários mascarados.
- **Validação:** testar a ordem alternativa e escolher a que mais concorda com o gabarito, sempre com **zero envios indevidos**. Na dúvida entre perguntar e escalar, nunca enviar.
- **Status:** Hipótese. A ordem final será registrada aqui após a avaliação.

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
- **A definir na tarefa da política:** se o CNPJ corrigido (10 casos) conta como "exato". Até lá, não contar.
- **Como reverter:** trocar o tratamento na regra 2 para `escalar` sempre.
- **Status:** Hipótese.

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
- **Status:** Hipótese.

## D-014. Dados incompletos: o que não é enviado

- **Contexto:** o pedido é que registros incompletos ou truncados nunca sejam enviados. Há também registros estruturalmente inteiros, mas sem data ou sem valor. Dos 146.439 pagamentos (protocolos) com algum registro elegível, 2.846 ficam sem data ou sem valor mesmo olhando todas as cópias (1.733 sem data, 1.129 sem valor).
- **Opções:** (a) enviar mesmo sem data ou valor; (b) bloquear, na extração, todo registro sem data ou sem valor; (c) bloquear, na decisão, o pagamento sem data ou sem valor em todas as cópias.
- **Escolha:** (c). Pagamento sem data ou sem valor em todas as cópias não é enviado: `escalar`. Data inválida conta como ausente. Na extração, o registro continua bloqueado só se for truncado ou cortado, não tiver protocolo (D-010) ou tiver valor negativo ou zero (D-013).
- **Justificativa:** a resposta deve citar fornecedor, data e valor, e na dúvida não se envia. O bloqueio é por pagamento porque uma cópia do mesmo protocolo pode completar a outra.
- **Validação (a fazer):** medir no gabarito com o motor de decisão. Até aqui, os 100 envios têm data e valor, o que é compatível com a regra, mas é evidência fraca: só cerca de 2% dos pagamentos são atingidos.
- **Implementação:** pendente; entra na etapa de decisão, com teste próprio. A coluna `elegivel_envio` não aplica esta regra.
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
- **Status:** Hipótese.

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

