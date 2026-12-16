# Arquitetura

Como o agente é montado, por que cada peça existe e o que foi descartado. Para rodar, veja o [README](../README.md). As decisões citadas como D-xxx estão em [DECISOES.md](DECISOES.md); os números, em [avaliacao.md](avaliacao.md) e [qualidade_dados.md](qualidade_dados.md).

**Em um minuto.** São nove etapas em lote, cada uma lendo o arquivo da anterior (tabela da seção 1). Três escolhas explicam o desenho:

- **Regras em código decidem a ação.** O erro mais grave exige comportamento previsível e auditável, e há só 200 exemplos rotulados para validar um modelo. Alternativas descartadas: LLM ou classificador decidindo a ação, e LLM redigindo as respostas (seção 6).
- **A busca só identifica o pagamento; a política decide a permissão.** Cada regra é uma função pura, testável uma a uma, e a área de quem pede vem sempre do cadastro, nunca do texto do pedido.
- **O agente entrega decisões e rascunhos, e não envia nada.** Há quatro pontos de intervenção humana: escalar (financeiro), pedir informação (solicitante), revisão do financeiro antes de qualquer mensagem e conferência prioritária dos 284 nomes aproximados (seção 7). A revisão é recomendação, ainda não implementada.

O resto do documento detalha: componentes (seção 3), alternativas descartadas (seção 6) e pontos de intervenção humana (seção 7).

## 1. Visão geral

O agente é um **pipeline em lote e determinístico**: cada etapa lê o arquivo da anterior, grava o seu e não depende de serviço externo. Não há LLM em nenhuma etapa ([D-007](DECISOES.md), [D-009](DECISOES.md)).

```
 base (data/raw, fora do Git)            data/processed (fora do Git)                 raiz do repositório
 ────────────────────────────            ────────────────────────────                 ───────────────────
 comprovantes/xml|txt|excel ─ parsers ─▶ comprovantes.parquet ─┐
                                                               ├─ busca ─▶ busca.parquet ─┐
 pedidos.csv | slack | .eml ─ pedidos ─▶ pedidos.parquet ──────┘                          │
                                                                                           ▼
 centros_de_custo.xlsx (cadastros: lido por todas as etapas)       política (regras puras) ─▶ decisão ─▶ decisoes.parquet
                                                                                                │
 treino/respostas_treino.csv ─ só mede (avaliação) e exclui os 200 do arquivo final             ▼
                                                              máscara e guarda ─▶ predicoes (valida) ─▶ predicoes.csv
```

| Etapa | Módulo | Lê | Grava | Por que existe |
|---|---|---|---|---|
| 1. Cadastros | `cadastros.py` | `centros_de_custo.xlsx` | (em memória) | A permissão depende de área dona, centro de custo padrão do fornecedor e área do solicitante. |
| 2. Comprovantes | `parsers/` | XML, TXT, Excel | `comprovantes.parquet` | Três formatos, vários layouts e muitos defeitos viram uma tabela única. |
| 3. Pedidos | `pedidos/` | CSV, Slack, `.eml` | `pedidos.parquet` | Três origens viram uma tabela única, com os campos extraídos do texto. |
| 4. Busca | `busca.py` | as duas tabelas | `busca.parquet` | Só identifica o pagamento; não decide nem checa permissão. |
| 5. Política | `politica.py` | (nada) | (nada) | As regras como funções puras: sem leitura de arquivo, testáveis uma a uma. |
| 6. Decisão | `decisao.py` | busca, pedidos, comprovantes, cadastros | `decisoes.parquet` | Ordem de precedência e redação da resposta. |
| 7. Máscara | `mascaramento.py` | (nada) | (nada) | Textos fixos das respostas e a guarda da regra 4. |
| 8. Predições | `predicoes.py` | as tabelas e o treino (só os ids) | `predicoes.csv` | Monta, valida e só então entrega o arquivo. |
| 9. Medição | `avaliacao.py`, `conferencias.py` | as saídas e o treino | `avaliacao.md` | Mede no gabarito e confere as 8.000 saídas sem ele. |

## 2. Princípios

1. **Zero envio indevido vem antes de tudo.** O erro mais grave é enviar a quem não tem permissão. Na dúvida, o agente pergunta ou escala ([D-025](DECISOES.md)). Cada dúvida possível tem uma regra explícita, e nenhuma delas pode resultar em envio.
2. **Determinismo e auditoria.** Regras, busca e respostas são código. A mesma base gera sempre o mesmo `predicoes.csv` ([seção 8](#8-reprodutibilidade-e-dados)). Qualquer decisão pode ser explicada pela `justificativa` e pela regra aplicada.
3. **Nada é adivinhado nem completado.** O que não está no registro ou no pedido fica nulo e vira um código de defeito. Quem decide é a busca ou a política ([qualidade_dados.md](qualidade_dados.md), seção 6).
4. **O gabarito só mede.** Nenhuma etapa do pipeline o lê; ele entra depois, em coluna separada, para a avaliação ([D-002](DECISOES.md)). Nenhuma regra ou limiar foi ajustado a um pedido específico.
5. **A base é sensível** ([D-006](DECISOES.md)). Fica fora do Git, os testes são sintéticos e nenhuma saída traz dado bancário completo.

## 3. Componentes

### 3.1 Cadastros (`cadastros.py`)

**O que faz.** Lê as três abas do cadastro: centros de custo (área dona e coluna `restrito`), fornecedores (razão social, CNPJ e centro de custo padrão) e solicitantes (nome, e-mail, área e id do Slack).

**Por quê.**
- A área do solicitante vem **sempre** do cadastro, identificada por e-mail ou id do Slack. A área escrita no pedido, ou na assinatura do e-mail, só é guardada como `area_declarada`, e a divergência com o cadastro é marcada; ela **nunca vale como permissão**, porque qualquer um poderia escrever o que quisesse ([D-015](DECISOES.md)).
- A coluna `restrito` é lida como lista de áreas autorizadas, sempre no sentido de restringir ([D-024](DECISOES.md)).
- O centro de custo padrão do fornecedor substitui o centro ausente do comprovante, nos limites das [D-011](DECISOES.md) e [D-012](DECISOES.md).

### 3.2 Parsers dos comprovantes (`parsers/`)

**O que faz.** Um parser por formato (`xml.py`, `txt.py`, `excel.py`), uma normalização campo a campo (`normalizacao.py`) e a tabela única (`tabela.py`), com 150.000 linhas. Cada campo tem a coluna normalizada e a `*_original`; os defeitos ficam em `defeitos`; `incompleto` e `elegivel_envio` dizem se o registro pode ser enviado.

**Por quê.**
- **O dicionário de layouts não vale como contrato.** O perfilamento ([`scripts/perfilar_base.py`](../scripts/perfilar_base.py)) achou três famílias de colunas no Excel, três elementos raiz no XML, sete formas de data e arquivos que um parser comum rejeita. Primeiro se mediu, depois se escreveu o parser ([qualidade_dados.md](qualidade_dados.md), seções 1 a 4).
- **XML lido registro a registro**, porque 10 arquivos são rejeitados inteiros por um parser padrão. Linhas quebradas são recuperadas; a quantidade é conferida pelos rodapés dos arquivos.
- **Um parser que não reconhece o layout interrompe a execução** em vez de descartar linhas em silêncio.
- **Elegibilidade do registro:** sem protocolo nunca é enviado ([D-010](DECISOES.md)); valor negativo ou zero é inválido ([D-013](DECISOES.md)); registro incompleto ou truncado nunca é enviado. A falta de data ou de valor é tratada por pagamento, na busca ([D-014](DECISOES.md)).
- **Centro de custo inexistente** e **fornecedor fora do cadastro** são sinalizados aqui e resolvidos na decisão ([D-011](DECISOES.md), [D-012](DECISOES.md)).
- **Data de referência fixa** (14/12/2026), e não "hoje", para a mesma base gerar sempre a mesma tabela.
- A coluna da conta de destino é gravada, mas **nunca é lida** pelas etapas seguintes: busca e decisão não têm essa coluna. O código de barras não vai para a coluna normalizada.

### 3.3 Pedidos (`pedidos/`)

**O que faz.** Três leitores (`leitor_csv.py`, `leitor_slack.py`, `leitor_eml.py`) produzem o mesmo tipo de pedido. `extracao.py` tira fornecedor, data, valor e forma do texto, só com regex e regras. `solicitante.py` identifica a pessoa no cadastro.

**Por quê.**
- **Regex e regras, não LLM** ([D-007](DECISOES.md)): a extração fica auditável, e a taxa de extração é medida ([qualidade_dados.md](qualidade_dados.md), seção 9.2). O que não dá para extrair com segurança fica nulo e vira um defeito; duas menções diferentes do mesmo campo também deixam o campo nulo.
- **O fornecedor fica como foi escrito.** Escolher quem é o fornecedor é decidir, e tem risco de envio indevido; isso é da busca ([D-020](DECISOES.md)).
- **Datas.** Dia ou mês sem ano usam a ocorrência mais recente que não passa da data do pedido ([D-016](DECISOES.md)). "Ontem" é o dia corrido anterior e todos os horários vão para `America/Sao_Paulo` ([D-017](DECISOES.md)). Um mês citado vira a faixa do mês inteiro, e é o mês do pagamento ([D-018](DECISOES.md)).
- **Valor aproximado vira faixa** de meia unidade do último dígito escrito ([D-019](DECISOES.md)).
- **Solicitante:** e-mail ou id mandam. Um e-mail ou id desconhecido nunca "cai" para o nome, para ninguém herdar a permissão de um colega só assinando com o nome dele ([D-015](DECISOES.md)).
- O gabarito entra depois da extração, em coluna separada.

### 3.4 Busca (`busca.py`)

**O que faz.** Para cada pedido, resolve o fornecedor, lista os pagamentos compatíveis e devolve um de quatro estados: `unico`, `multiplos`, `nenhum` ou `sem_informacao_minima`. Só identifica; não decide a ação, não checa permissão, não lê o gabarito nem colunas bancárias.

**Por quê.**
- **Chave exata primeiro.** O fornecedor é achado pela razão social do cadastro, e o pagamento, pelo CNPJ. Comprovante sem CNPJ só entra pelo nome exato.
- **Nome aproximado só com três condições juntas** ([D-004](DECISOES.md), [D-021](DECISOES.md)): um único candidato com similaridade de pelo menos 85 (rapidfuzz), margem de 10 pontos sobre o segundo e confirmação por data ou valor. O perfilamento mostrou fornecedores diferentes com nomes até 93% parecidos, e 1.299 das 1.805 empresas do cadastro têm outra com 85 ou mais: similaridade sozinha não separa erro de grafia de outra empresa.
- **Nome ambíguo** vira `multiplos`, e a resposta pede a razão social ou o CNPJ, **salvo no segundo caminho** (alternativa A da [D-021](DECISOES.md)). Quando o primeiro caminho deixa o nome ambíguo e o pedido não é de folha, a busca aceita o fornecedor se, entre os nomes com similaridade de 85 ou mais, **exatamente um** tem pagamento com data **e** valor compatíveis, ele está no cadastro e tem um só pagamento assim. Um nome pago fora do cadastro conta como concorrente, mas nunca é aceito. A resolução vira `aproximado`, com a flag `fornecedor_aproximado_por_data_e_valor`, e a justificativa do pedido ganha a nota "Nome do fornecedor aproximado e confirmado por data e valor.". A resposta usa o nome do cadastro, nunca o escrito no pedido. A flag `alternativa_a` de `resolver_fornecedor` liga e desliga o segundo caminho.
- **Mesmo protocolo é o mesmo pagamento** (regra 3). As cópias são consolidadas, e entre vias vale a 2ª. Cópias com data, valor ou CNPJ diferentes marcam conflito, e o pagamento não é escolhido.
- **Pagamento sem data ou sem valor em todas as cópias** aparece como candidato, mas nunca é o escolhido ([D-014](DECISOES.md)). O que conta como "compatível" está na [D-022](DECISOES.md). **Data no futuro conta como ausente** ([D-023](DECISOES.md)).
- **Pedido com campo que a extração não conseguiu ler** (várias datas, vários valores, vários fornecedores, número que sobrou no texto) **não filtra**: vira `sem_informacao_minima`, e o agente pergunta.

### 3.5 Política (`politica.py`)

**O que faz.** As regras da política de atendimento como funções puras: recebem um `Caso` e devolvem um `Veredito` (ação, regra, justificativa e o que perguntar) ou `None` quando não se aplicam.

**Por quê.**
- **Funções puras** (sem leitura de arquivo) permitem **um teste por regra** e mudar a ordem sem tocar nas regras.
- **Permissão** ([D-024](DECISOES.md)): a folha (`CC-RH-02`) só vai para RH ou Finanças; os demais centros, só para a área dona. Centro ausente ou desconhecido não libera ninguém.
- **Finanças** só é solicitante na folha, pela leitura literal da política ([D-025](DECISOES.md)).
- **Mais de um pagamento** ([D-026](DECISOES.md)): sem permissão para nenhum candidato, escalar; com permissão para algum, perguntar só o que o pedido ainda não disse.
- **Centro escrito diferente do padrão do fornecedor** escala, e todo pagamento do fornecedor da folha conta como folha ([D-029](DECISOES.md)).

### 3.6 Decisão (`decisao.py`)

**O que faz.** Monta o `Caso` de cada pedido, aplica as regras na ordem escolhida (a primeira que se aplica decide) e redige a resposta. Grava `decisoes.parquet`, que também guarda o que a busca identificou mesmo quando não se envia.

**Por quê.** A ordem de precedência é a [D-005](DECISOES.md), e é configurável (`--ordem`) para poder ser medida:

1. Solicitante fora do cadastro: escalar.
2. Finanças fora da folha: escalar ([D-025](DECISOES.md)).
3. Informação mínima insuficiente: perguntar (regra 6). Pedido de folha de quem não é de RH nem Finanças: escalar.
4. Nenhum comprovante: escalar (regra 5).
5. Vários pagamentos: perguntar (regra 3), ou escalar se ninguém tem permissão.
6. Um pagamento: sem permissão, escalar (regras 1 e 2, [D-029](DECISOES.md)); com permissão, enviar.

Se nenhuma regra se aplica, o padrão é **escalar**.

No `decisoes.parquet`, `protocolo` e `arquivo` só ficam preenchidos em `enviar`; o que a busca identificou nos outros casos vai em colunas internas (`protocolo_identificado`, `arquivo_identificado` e `protocolos_candidatos`). É o `predicoes.csv` que também preenche os dois campos em algumas escaladas e perguntas, no formato do treino ([D-028](DECISOES.md); veja a [seção 3.8](#38-predições-predicoespy)).

### 3.7 Máscara e guarda (`mascaramento.py`)

**O que faz.** Define os três modelos de resposta e a guarda final.

**Por quê** ([D-027](DECISOES.md), regra 4 da política).
- **Modelos fixos, sem LLM.** O envio cita a razão social do cadastro, a data e o valor; a pergunta diz só o que falta e **não lista pagamentos**, porque quem pergunta pode não ter permissão para vê-los ([D-026](DECISOES.md)); a escalada tem sempre o mesmo texto, sem fornecedor, valor nem motivo. Um texto fixo não vaza o que nunca recebeu.
- **Guarda:** resposta com mais de 5 linhas, ou com mais de 4 dígitos seguidos (fora data e valor em reais), é trocada pela escalada padrão e a decisão vira `escalar`. A guarda cobre o dado inesperado, por exemplo uma conta escrita no nome de um fornecedor.
- **Limite:** a guarda reconhece números, não dado sensível escrito de outra forma.

### 3.8 Predições (`predicoes.py`)

**O que faz.** Recalcula as decisões na ordem adotada, tira os 200 pedidos do gabarito, preenche `protocolo` e `arquivo` no formato do treino, grava o CSV e o valida.

**Por quê.**
- **Colunas e arquivo** ([D-001](DECISOES.md), [D-002](DECISOES.md)): nomes em minúsculas, numa constante única; só os 7.800 pedidos sem gabarito. O agente roda nos 8.000 para poder ser medido nos 200.
- **`protocolo` e `arquivo` no padrão do treino** ([D-028](DECISOES.md)): listas separadas por ` | `, cortadas em 6 itens com ` | ...`. A coluna `acao` é a única que autoriza envio; `--formato estrito` restringe os dois campos a `enviar`.
- **Valida antes de entregar:** 7.800 linhas, ids únicos e fora do gabarito, cabeçalho exato, ações válidas, `enviar` com protocolo e arquivo, até 5 linhas, nenhum e-mail, CNPJ, nome de solicitante ou sequência longa de dígitos, e leitura idêntica pelo módulo `csv` e pelo `pandas`. Grava num arquivo temporário e só então substitui o `predicoes.csv`: uma validação que falha não deixa um arquivo ruim no lugar.

### 3.9 Medição (`avaliacao.py`, `conferencias.py`)

**O que faz.** Mede a busca e a decisão no gabarito (matriz de confusão, classes de erro, limite estatístico) e roda conferências que **não usam o gabarito**.

**Por quê.**
- **Erros em classes**, porque nem todo erro pesa igual: grave é enviar indevidamente, médio é perder uma automação, leve é trocar perguntar por escalar.
- **Teste de estresse de permissão** nos 8.000 pedidos: troca a área do solicitante por cada área do cadastro e confere se só a área dona recebe. O critério foi reescrito à parte, sem reaproveitar as funções do motor, para os dois não repetirem o mesmo erro.
- **Conferência das respostas:** forma, conteúdo e ausência de dígitos soltos, em todas as saídas.
- Mede só: nada aqui altera regra, limiar ou texto.

## 4. Da regra da política ao código

| Regra da política | Onde está | Teste |
|---|---|---|
| 1. Folha só para RH ou Finanças | `areas_permitidas`, `_negar` e `financas_so_na_folha` em `politica.py` | `test_regra_1_folha_so_para_rh_ou_financas` |
| 2. Só a área dona do centro de custo | `areas_permitidas` e `centro_do_pagamento` | `test_regra_2_so_a_area_dona_recebe` |
| 3. Mais de um pagamento; mesmo protocolo é o mesmo pagamento | `regra_3_mais_de_um_pagamento`; `agrupar_pagamentos` em `busca.py` | `test_regra_3_varios_pagamentos_pergunta_o_que_falta` |
| 4. Dados bancários | `mascaramento.py` e a busca, que não lê a conta | `test_guarda_reprova_conta_e_codigo_de_barras`, `test_guarda_aceita_os_quatro_ultimos_digitos` |
| 5. Sem comprovante | `regra_5_sem_comprovante` | `test_regra_5_sem_comprovante_escala` |
| 6. Informação mínima | `regra_6_informacao_minima` | `test_regra_6_sem_informacao_minima_pergunta` |
| Finanças fora da folha ([D-025](DECISOES.md)) | `financas_so_na_folha` | `test_financas_fora_da_folha_sempre_escala` |
| Centro diferente do padrão ([D-029](DECISOES.md)) | `centro_difere_do_padrao` | `test_pagamento_comum_com_centro_diferente_do_padrao_escala`, `test_folha_com_centro_de_outra_area_escala` |

Os testes das regras 1, 2, 3, 5 e 6 estão em `tests/test_politica.py`, o da regra 4, em `tests/test_mascaramento.py`, e os demais, em `tests/test_decisao.py`.

**Parser → teste.** Cada parser de comprovante e cada leitor de pedido tem testes próprios, com registros e pedidos inventados, montados no próprio teste (nada copiado da base).

| Parser ou leitor | Arquivo de teste | Testes | O que provam |
|---|---|---|---|
| XML (`parsers/xml.py`) | `tests/test_parser_xml.py` | `test_le_os_dois_layouts_conserta_defeitos_e_marca_truncado`, `test_falha_em_vez_de_descartar_texto_desconhecido` | Lê os dois layouts, conserta `&` sem escape e tag sem fechamento, marca o registro truncado como incompleto; texto desconhecido interrompe a leitura. |
| TXT (`parsers/txt.py`) | `tests/test_parser_txt.py` | `test_pipe_ignora_linha_em_branco_e_rodape`, `test_rodape_que_nao_confere_interrompe_a_leitura`, `test_ponto_e_virgula_recupera_linha_e_le_latin1`, `test_largura_fixa_marca_linha_cortada_e_os_campos_atingidos` | Os três layouts (pipe, ponto e vírgula, largura fixa); recupera linha colada, lê latin-1, marca a linha cortada e os campos atingidos; rodapé que não confere interrompe a leitura. |
| Excel (`parsers/excel.py`) | `tests/test_parser_excel.py` | `test_acha_o_cabecalho_e_ignora_branco_total_e_aba_oculta`, `test_coluna_desconhecida_interrompe_a_leitura` | Acha o cabeçalho, ignora linha em branco, linha de total e aba oculta; coluna desconhecida interrompe a leitura. Os testes usam um só conjunto de nomes de coluna: os outros apelidos do mapa `COLUNAS` não têm teste próprio. |
| Pedidos em CSV (`pedidos/leitor_csv.py`) | `tests/test_pedidos_leitores.py` | `test_csv` | Data e hora no fuso de São Paulo, e-mail em minúsculas, área declarada e texto. |
| Pedidos do Slack (`pedidos/leitor_slack.py`) | `tests/test_pedidos_leitores.py` | `test_slack_converte_o_horario_para_sao_paulo` | O horário em UTC vai para São Paulo (01:30 UTC do dia 4 é dia 3); o id do Slack é guardado e não há e-mail. |
| Pedidos em e-mail (`pedidos/leitor_eml.py`) | `tests/test_pedidos_leitores.py` | `test_eml_repara_o_remetente_e_separa_a_assinatura` | Repara o remetente com acento cru no cabeçalho, separa corpo e assinatura (nome e área) e lê a data com fuso. |

Também têm testes, fora da tabela, a normalização e a tabela única de comprovantes (`tests/test_tabela.py`), a extração de campos do texto (`tests/test_pedidos_extracao.py`) e a identificação do solicitante e a tabela de pedidos (`tests/test_pedidos_tabela.py`).

## 5. Camadas contra envio indevido

Nenhuma camada sozinha basta; cada uma cobre uma falha possível das outras.

| Camada | O que impede | Decisão |
|---|---|---|
| Identificação do solicitante pelo cadastro | Herdar a permissão de outra pessoa ou área escrevendo no texto | [D-015](DECISOES.md) |
| Solicitante fora do cadastro escala, antes de qualquer pergunta | Responder a quem não se sabe quem é | [D-025](DECISOES.md) |
| Finanças só na folha | Enviar a quem a política não reconhece como solicitante | [D-025](DECISOES.md) |
| Permissão por centro de custo, que só restringe | Enviar a outra área; centro desconhecido não libera ninguém | [D-024](DECISOES.md), [D-011](DECISOES.md), [D-012](DECISOES.md) |
| Centro diferente do padrão do fornecedor escala | Dado de centro errado mandando o comprovante, inclusive da folha, à área errada | [D-029](DECISOES.md) |
| Elegibilidade do registro e do pagamento | Enviar comprovante sem protocolo, incompleto, inválido, sem data ou sem valor | [D-010](DECISOES.md), [D-013](DECISOES.md), [D-014](DECISOES.md) |
| Nome aproximado com três condições | Enviar o comprovante de outra empresa de nome parecido | [D-004](DECISOES.md), [D-021](DECISOES.md) |
| Segundo caminho do nome ambíguo (alternativa A): data **e** valor, fornecedor do cadastro e pagamento único; só fora da folha; flag e nota na justificativa | Aceitar um nome ambíguo sem confirmação forte; passar despercebido na revisão. A permissão é checada depois, como em qualquer envio | [D-021](DECISOES.md) |
| Vários pagamentos possíveis perguntam, sem listar | Escolher no chute; revelar pagamentos | [D-026](DECISOES.md) |
| Respostas de modelo fixo e guarda | Conta, código de barras ou mais de 5 linhas na resposta | [D-027](DECISOES.md) |
| Validação do `predicoes.csv` | Entregar arquivo com dado pessoal, sequência de dígitos ou formato errado | [D-001](DECISOES.md), [D-028](DECISOES.md) |
| Teste de estresse e conferência das respostas | Regra de permissão frouxa ou resposta fora do padrão, em qualquer um dos 8.000 pedidos | [D-005](DECISOES.md) |

## 6. Alternativas descartadas

| Alternativa | Por que não | Decisão |
|---|---|---|
| **LLM decidindo a ação** | O erro mais grave exige comportamento previsível e auditável, e só há 200 exemplos rotulados para validar um modelo. | [D-007](DECISOES.md), [D-009](DECISOES.md) |
| Classificador de ML, ou modelo de "segunda opinião" | Pouco dado rotulado; um modelo assim só poderia rebaixar `enviar` para perguntar ou escalar, e precisaria de novo conjunto rotulado. | [D-009](DECISOES.md) |
| LLM redigindo as respostas | Um texto livre pode vazar o que recebeu; o modelo fixo não vaza o que nunca recebeu. | [D-027](DECISOES.md) |
| **Ordem de precedência `permissao_antes`** (escalar por permissão antes de perguntar) | Dá a mesma matriz nos 200 e a mesma ação nos 8.000. Fica a `base` porque decide permissão sobre um pagamento já identificado (a alternativa usa o centro padrão do fornecedor como substituto) e tem uma regra a menos. | [D-005](DECISOES.md) |
| **Alternativa B do nome aproximado** (exigir data e valor, manter a margem de 10 e permitir outros nomes acima de 85) | Resolveria 110 pedidos sem gabarito, contra 284 da A. A autora adotou a A, que exige o mesmo (data e valor) e é mais clara de explicar; a B não foi adotada. | [D-021](DECISOES.md) |
| **Regra única de antes, sem segundo caminho** | Deixava como pergunta os 10 envios do gabarito e 289 pedidos sem gabarito (271 com um só pagamento compatível). Fica como caminho de reversão: `alternativa_a=False`, ou a tag `regra-conservadora`. | [D-021](DECISOES.md) |
| Limiar de similaridade sozinho para o nome | Há fornecedores diferentes com nomes até 93% parecidos. | [D-004](DECISOES.md), [D-021](DECISOES.md) |
| Inferir o fornecedor fora do cadastro pelo nome parecido | Sem cadastro não há centro de custo padrão; sem centro, não há como checar a permissão. | [D-012](DECISOES.md) |
| Escalar sempre que o centro de custo for inexistente | Perderia envios com fornecedor identificado por CNPJ exato. A regra adotada usa o padrão do fornecedor só nesse caso. | [D-011](DECISOES.md) |
| Usar a área escrita no pedido ou na assinatura | Qualquer um escreveria o que quisesse. | [D-015](DECISOES.md) |
| Resolver o fornecedor já na extração | Escolher o fornecedor é decidir, e tem risco de envio indevido. | [D-020](DECISOES.md) |
| Data sem ano sempre no ano do pedido, ou deixada sem data | Comprovante é de pagamento já feito: a ocorrência mais recente que não passa da data do pedido respeita isso sem perder a data. | [D-016](DECISOES.md) |
| Mês citado como mês de competência (pagamento no mês seguinte) | Medido: 487 de 487 pedidos de folha com valor exato foram pagos no mês citado. | [D-018](DECISOES.md) |
| Valor aproximado como exato, com percentual fixo ou com uma unidade inteira para cada lado | A faixa mais estreita que cobre os dados reduz o risco de um pagamento errado parecer o único candidato. Medido: a diferença ficou entre −0,44 e +0,49 da unidade escrita. | [D-019](DECISOES.md) |
| Horários em UTC; "ontem" como dia útil | Em São Paulo os horários do Slack caem no mesmo expediente do CSV e do e-mail; em UTC, não. "Dia corrido" é hipótese que não pôde ser validada. | [D-017](DECISOES.md) |
| Enviar comprovante sem protocolo, com valor negativo ou zero, ou sem data ou valor | Sem protocolo não há como saber se dois registros são o mesmo pagamento, e a resposta precisa citar data e valor. | [D-010](DECISOES.md), [D-013](DECISOES.md), [D-014](DECISOES.md) |
| Bloquear por registro (e não por pagamento) quando falta data ou valor | Outra cópia do mesmo protocolo pode completar o dado. | [D-014](DECISOES.md) |
| Ler "time financeiro" como só o destinatário das escaladas | A leitura literal da política é a que envia menos. | [D-025](DECISOES.md) |
| Ignorar a coluna `restrito` | O cadastro pode ganhar outro centro restrito; lida como restrição, o erro possível é escalar demais, não enviar demais. | [D-024](DECISOES.md) |
| Perguntar listando os pagamentos candidatos | Revelaria pagamentos a quem depois pode não ter permissão. | [D-026](DECISOES.md) |
| Fechar a brecha da folha só registrando o limite | A regra geral só restringe e não muda nenhuma ação nos 8.000. | [D-029](DECISOES.md) |
| `protocolo` e `arquivo` só em `enviar` no CSV final | O treino também os preenche em escaladas e perguntas. Mantido como `--formato estrito`. | [D-028](DECISOES.md) |
| Grafia das colunas do site; incluir os 200 no arquivo | O site remete ao padrão do treino; o arquivo comparado traz só os 7.800 sem gabarito. | [D-001](DECISOES.md), [D-002](DECISOES.md) |
| Responder direto pelo canal de origem, ou dentro da planilha de pedidos | Sem autenticar o remetente, um pedido falso receberia o comprovante; e a planilha de pedidos só é lida, sem onde responder. | [D-031](DECISOES.md) |
| Usar o código de barras para achar duplicatas | Há boletos repetidos com códigos de barras diferentes ([qualidade_dados.md](qualidade_dados.md), seção 4.4). A chave é o protocolo. | (sem D) |

## 7. Pontos de intervenção humana

O agente entrega **decisões e rascunhos**: ele não envia e-mail nem mensagem e não anexa arquivos. As pessoas entram assim (contagens em `predicoes.csv`):

| Ponto | Quando | Quem | O que o agente entrega | Pedidos |
|---|---|---|---|---|
| **Escalar** | Comprovante não encontrado, ou solicitante sem permissão ou fora do cadastro | Time financeiro | Resposta fixa ao solicitante avisando que o financeiro vai retornar; `justificativa` com a regra; `protocolo` e `arquivo` quando o pagamento foi identificado | 1.961 (1.169 por permissão com pagamento identificado, 765 sem comprovante utilizável, 25 de Finanças fora da folha, 2 sem permissão para nenhum de vários pagamentos) |
| **Pedir informação** | O pedido não identifica o pagamento, ou há mais de um possível | Solicitante | Resposta que diz exatamente o que falta; nos pedidos com vários pagamentos, os protocolos candidatos aparecem no `predicoes.csv` (nunca na resposta) | 1.959 (984 por vários pagamentos, 3 deles por nome ainda ambíguo, e 975 por informação insuficiente) |
| **Revisão do financeiro** | Antes de qualquer mensagem sair | Time financeiro | Todo texto de `resposta_rascunho` é um rascunho | 7.800 |
| **Conferência prioritária** | Nome do fornecedor aproximado e confirmado por data e valor (alternativa A, [D-021](DECISOES.md)) | Time financeiro | A nota "Nome do fornecedor aproximado e confirmado por data e valor." na `justificativa`. A fila de revisão não está implementada: é a recomendação | 284 (278 `enviar` e 6 `pedir_informacao`) |

Três observações sobre essa tabela:

- A revisão do financeiro **não está implementada**: é a forma de operar que o desenho permite. Ela é recomendada ao menos para os `enviar`, porque o remetente do pedido não é autenticado ([D-015](DECISOES.md)): um e-mail ou id do Slack falsificado herdaria a permissão da pessoa.
- Não há fila nem acompanhamento: o pipeline é em lote e a resposta a uma pergunta não é lida de volta.
- As escaladas com `protocolo` e `arquivo` preenchidos não são autorizações. Um sistema que anexe o arquivo sem olhar `acao` enviaria um comprovante a quem não tem permissão ([D-028](DECISOES.md)).

### Entrega da resposta ao solicitante

O case pede a decisão e o rascunho, não o envio ([D-031](DECISOES.md)). O caminho de volta abaixo é **hipótese de produção**: nada disso está implementado. Os campos citados são só os nomes que cada origem traz.

| Origem | O que o pedido traz | Como poderia voltar |
|---|---|---|
| E-mail | Remetente e identificador da mensagem | Resposta ao próprio e-mail. |
| Slack | Id do usuário e horário da mensagem, sem o canal | Mensagem direta ao usuário. Responder na conversa original exigiria o canal, que a exportação não traz. |
| CSV | Nome, e-mail, área e texto, sem número de chamado | Não há canal: a planilha só é lida. A saída natural é um e-mail ao endereço da linha. |

Fluxo proposto: o agente gera a decisão e o rascunho; o time financeiro revisa numa fila; só então um módulo de envio entrega pelo canal de origem, ou por e-mail para todas as origens, que é mais simples. A revisão fica entre o agente e o envio porque o remetente não é autenticado ([D-015](DECISOES.md)). O `predicoes.csv` não tem coluna de origem nem de destino (as colunas seguem o case, [D-001](DECISOES.md)); a origem de cada pedido fica nas tabelas internas de `data/processed/`, fora do Git.

## 8. Reprodutibilidade e dados

- **Mesma base, mesma saída.** A data de referência é fixa, a ordem das linhas é a do identificador do pedido, e o SHA-256 do `predicoes.csv` saiu igual em execuções repetidas e refazendo todo o pipeline a partir da base.
- **Ambiente.** Python 3.14.6 em desenvolvimento; o mínimo declarado é 3.11 ([D-008](DECISOES.md)).
- **Artefatos locais** em `data/processed/` (fora do Git): `comprovantes.parquet` (tem a conta de destino completa), `pedidos.parquet` (nomes, e-mails e texto dos pedidos), `busca.parquet`, `decisoes.parquet` e `avaliacao.md`. Nenhum vai para o repositório.
- **Prazo.** O envio do repositório foi fixado em 16/12/2026, 12h, mais restritivo que o prazo oficial ([D-003](DECISOES.md)).

## 9. Limites conhecidos

Detalhes em [avaliacao.md](avaliacao.md) (Limites) e [qualidade_dados.md](qualidade_dados.md) (seções 8 e 9.5).

- Os 200 do gabarito foram consultados durante o desenvolvimento, e os 7.800 restantes não têm gabarito: a taxa de acerto fora do treino não foi medida.
- Zero erro grave em 200 não é risco zero. A regra de três supõe casos parecidos com os futuros, e os pedidos seguem poucos moldes.
- O teste de estresse cobre a permissão, não se o pagamento é o certo nem quem é o remetente. O critério foi escrito pelo mesmo autor do motor.
- O segundo caminho do nome ambíguo (alternativa A) depende de data e valor extraídos do texto livre: uma extração errada dos dois ao mesmo tempo poderia confirmar o fornecedor errado. O teste de risco (0 pagamentos errados em 1.563 pedidos com vizinho de 85 ou mais) usa o nome certo, não um nome com erro, e 0 não prova risco zero ([D-021](DECISOES.md)). Os 10 erros do gabarito que sobravam motivaram a D-021, e isso não estima o acerto nos 7.800.
- "Ontem" não pôde ser validado contra os comprovantes, que vão até outubro de 2026 ([D-017](DECISOES.md)).
- Em uma base com rateio entre centros de custo, a regra da [D-029](DECISOES.md) mandaria ao financeiro pagamentos legítimos.
- A folha tem poucos pagamentos na base: os 500 pedidos de folha apontam para 4 pagamentos.

## 10. Onde cada decisão aparece

| Decisão | Assunto | Seção |
|---|---|---|
| [D-001](DECISOES.md) | Nomes e estilo das colunas do `predicoes.csv` | 3.8, 6 |
| [D-002](DECISOES.md) | 7.800 linhas no arquivo, 8.000 processados | 2, 3.8, 6 |
| [D-003](DECISOES.md) | Prazo de envio | 8 |
| [D-004](DECISOES.md) | Pagamento identificável: três condições para o nome aproximado | 3.4, 5, 6 |
| [D-005](DECISOES.md) | Ordem de precedência | 3.6, 5, 6 |
| [D-006](DECISOES.md) | Base tratada como sensível | 2 |
| [D-007](DECISOES.md) | Pipeline determinístico, LLM não usado | 1, 3.3, 6 |
| [D-008](DECISOES.md) | Ambiente (Python) | 8 |
| [D-009](DECISOES.md) | ETL determinístico; ML só como apoio | 1, 6 |
| [D-010](DECISOES.md) | Registro sem protocolo nunca é enviado | 3.2, 5, 6 |
| [D-011](DECISOES.md) | Centro de custo inexistente | 3.1, 3.2, 5, 6 |
| [D-012](DECISOES.md) | Fornecedor fora do cadastro | 3.1, 3.2, 5, 6 |
| [D-013](DECISOES.md) | Valor negativo ou zero | 3.2, 5, 6 |
| [D-014](DECISOES.md) | Pagamento sem data ou valor não é enviado | 3.2, 3.4, 5, 6 |
| [D-015](DECISOES.md) | Área do solicitante pelo cadastro | 3.1, 3.3, 5, 6, 7 |
| [D-016](DECISOES.md) | Data sem ano | 3.3, 6 |
| [D-017](DECISOES.md) | Datas relativas e fuso | 3.3, 6, 9 |
| [D-018](DECISOES.md) | Mês citado vira período | 3.3, 6 |
| [D-019](DECISOES.md) | Valor aproximado vira faixa | 3.3, 6 |
| [D-020](DECISOES.md) | Fornecedor fica como escrito | 3.3, 6 |
| [D-021](DECISOES.md) | Limiar, margem, nome ambíguo e alternativa A (segundo caminho) | 3.4, 5, 6, 7, 9 |
| [D-022](DECISOES.md) | Pagamento compatível com o pedido | 3.4 |
| [D-023](DECISOES.md) | Data no futuro conta como ausente | 3.4 |
| [D-024](DECISOES.md) | Coluna `restrito` | 3.1, 3.5, 5, 6 |
| [D-025](DECISOES.md) | Na dúvida sobre a permissão, escalar; Finanças só na folha | 2, 3.5, 3.6, 5, 6 |
| [D-026](DECISOES.md) | Vários pagamentos: perguntar ou escalar | 3.5, 3.7, 5, 6 |
| [D-027](DECISOES.md) | Respostas de modelo fixo e guarda | 3.7, 5, 6 |
| [D-028](DECISOES.md) | `protocolo` e `arquivo` por ação | 3.6, 3.8, 6, 7 |
| [D-029](DECISOES.md) | Centro diferente do padrão do fornecedor | 3.5, 3.6, 5, 6, 9 |
| [D-031](DECISOES.md) | Entrega da resposta ao solicitante | 6, 7 |
