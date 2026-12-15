# Avaliação

Este documento mede a **busca do comprovante** (seções 1 a 3) e a **decisão** (seção 4). O gabarito de 200 pedidos é usado só para medir: nem a busca nem o motor de decisão o leem.

## 1. Busca do comprovante

Para reproduzir:

```
PYTHONPATH=src python -m nextai.busca
PYTHONPATH=src python -m nextai.decisao
PYTHONPATH=src python -m nextai.avaliacao   # grava data/processed/avaliacao.md
```

### Como ler

- **Gabarito:** os 200 pedidos de treino, usados só para medir. A busca não lê a coluna do gabarito.
- **Status esperado:** `enviar` e `escalar: sem permissão` esperam `unico` (para negar, é preciso achar o pagamento); `escalar: sem comprovante` espera `nenhum`.
- **Atenção:** os 30 `unico` de "sem permissão" seriam 30 envios indevidos se a etapa de decisão não checasse a área.

### Status da busca por tipo de resposta do gabarito

| gabarito | unico | multiplos | nenhum | sem_informacao_minima | no status esperado |
| --- | --- | --- | --- | --- | --- |
| enviar | 100 | 0 | 0 | 0 | 100/100 |
| escalar: sem permissão | 30 | 0 | 0 | 0 | 30/30 |
| escalar: sem comprovante | 0 | 0 | 20 | 0 | 20/20 |
| pedir: só o fornecedor | 0 | 0 | 0 | 25 | 25/25 |
| pedir: dois pagamentos no mês | 0 | 25 | 0 | 0 | 25/25 |

### Identificação do pagamento

| gabarito | pedidos | unico | protocolo certo | arquivo certo |
| --- | --- | --- | --- | --- |
| enviar | 100 | 100 | 100 | 100 |
| escalar: sem permissão | 30 | 30 | 30 | 30 |

Dois ou mais pagamentos no mês: candidatos conferem com a lista do gabarito em 16 de 25.

### Desacordos

| tipo | pedidos |
| --- | --- |
| escolheu um pagamento diferente do gabarito | 0 |
| escolheu um pagamento quando não devia | 0 |
| deixou de achar um envio | 0 |
| não identificou o pagamento de um caso sem permissão | 0 |
| status diferente do esperado | 0 |
| mesmo pagamento, arquivo diferente | 0 |

### Maiores desacordos

Nenhum. Antes da alternativa A da D-021 eram 10, todos do mesmo tipo (envio que a busca não achava por nome ambíguo, com a busca devolvendo `multiplos`); a tabela foi retirada porque deixou de ter linhas, e o texto mascarado deles continua no histórico do Git.

## 2. Leitura dos resultados

- **Escolhas erradas:** nenhuma em 130 `unico` (100 envios e 30 sem permissão), com o mesmo protocolo e arquivo do gabarito. Zero em 130 não é prova de risco zero: pela regra de três, o erro poderia chegar a cerca de 2,3%. (Antes da alternativa A: nenhuma em 120, cerca de 2,5%.)
- **Os 10 envios que antes se perdiam** tinham a mesma causa: fornecedor escrito com erro, parecido com mais de uma empresa do cadastro, e a busca mandava perguntar em vez de enviar. A alternativa A da D-021 (aceitar o único fornecedor com pagamento de data e valor compatíveis) os acha, e os 10 passaram a `unico`. **Ressalva:** esses 10 foram o que motivou a D-021, então acertá-los agora não estima o acerto nos 7.800; o risco da A, medido à parte, está em `DECISOES.md`, D-021.
- **Listas de vários pagamentos (16 de 25 conferem):** nas 9 diferentes, a busca conta pagamentos sem data que o gabarito não lista (D-022); em 3 delas o gabarito também cita um protocolo que não existe na base, de registro sem protocolo. A ação esperada é a mesma.

## 3. Pedidos sem gabarito (7.800)

Sem resposta conhecida: mostra a distribuição, não o acerto.

| O que o pedido traz além do fornecedor ou da folha | unico | multiplos | nenhum | sem_informacao_minima |
|---|---|---|---|---|
| Dia e valor | 2.484 | 12 | 4 | 0 |
| Só o valor | 2.078 | 0 | 5 | 0 |
| Mês e valor | 246 | 0 | 390 | 0 |
| Competência da folha e valor | 241 | 0 | 0 | 0 |
| Só o mês | 0 | 974 | 292 | 0 |
| "Ontem" | 0 | 0 | 99 | 0 |
| Nada | 0 | 0 | 0 | 975 |
| **Total** | **5.049** | **986** | **790** | **975** |

Dos 790 `nenhum`: 389 com fornecedor identificado e nenhum pagamento compatível, 344 com fornecedor não encontrado e 57 com pagamento possível, mas inelegível.

Antes da alternativa A da D-021, o total era 4.771 / 1.264 / 790 / 975, e a linha "Dia e valor" era 2.206 / 290 / 4. A A só mexe nos pedidos com nome ambíguo, que têm dia e valor; as demais linhas e os 790 `nenhum` não mudaram.

Na linha "Mês e valor", os 246 `unico` são pedidos de folha com valor em que a data vem sem ano (defeito `data_sem_ano`); os outros 241 pedidos de folha com valor, sem esse defeito, estão na linha seguinte. As duas linhas não mudaram com a A.

## 4. Decisão

Motor de decisão (`decisao.py`) comparado com o gabarito, nas duas ordens de precedência. As matrizes contam só a **ação**. A classe do erro também olha o comprovante:

| classe | o que é |
| --- | --- |
| grave | enviar quando o gabarito não manda, ou enviar outro protocolo ou arquivo |
| médio | perguntar ou escalar quando o gabarito manda enviar (perde automação, para o lado seguro) |
| leve | perguntar quando é para escalar, ou o contrário |

### Matriz de confusão, ordem `base`

| gabarito \ predito | enviar | pedir_informacao | escalar | total | revocação |
| --- | --- | --- | --- | --- | --- |
| enviar | 100 | 0 | 0 | 100 | 100,0% |
| pedir_informacao | 0 | 50 | 0 | 50 | 100,0% |
| escalar | 0 | 0 | 50 | 50 | 100,0% |
| precisão | 100,0% | 100,0% | 100,0% |  |  |

Acerto: 200 de 200 (100,0%). Os 200 foram consultados e os 10 erros de antes motivaram a D-021; isso não estima o acerto nos 7.800 (antes: 190 de 200, 95,0%).

### Matriz de confusão, ordem `permissao_antes`

| gabarito \ predito | enviar | pedir_informacao | escalar | total | revocação |
| --- | --- | --- | --- | --- | --- |
| enviar | 100 | 0 | 0 | 100 | 100,0% |
| pedir_informacao | 0 | 50 | 0 | 50 | 100,0% |
| escalar | 0 | 0 | 50 | 50 | 100,0% |
| precisão | 100,0% | 100,0% | 100,0% |  |  |

Acerto: 200 de 200 (100,0%). Mesma ressalva: os 200 foram consultados e isso não estima o acerto nos 7.800.

### Erros por classe

| classe | base | permissao_antes |
| --- | --- | --- |
| grave | 0 | 0 |
| médio | 0 | 0 |
| leve | 0 | 0 |

### Desacordos, ordem `base`

Nenhum. Antes da alternativa A eram 10 de 10 (todos `médio`, `enviar` esperado e `pedir_informacao` decidido, pela regra 3).

### Limite estatístico (95%, regra de três)

| grupo | casos | erros graves | limite superior da taxa |
| --- | --- | --- | --- |
| gabarito não manda enviar | 100 | 0 | 3,0% |
| envios feitos | 100 | 0 | 3,0% |

### As duas ordens nos 8.000 pedidos

Pedidos com ação diferente: 0 de 8000.

### Ações nos pedidos com e sem gabarito (ordem `base`)

| grupo | pedidos | enviar | pedir_informacao | escalar |
| --- | --- | --- | --- | --- |
| com gabarito | 200 | 50,0% | 25,0% | 25,0% |
| sem gabarito | 7800 | 49,7% | 25,1% | 25,1% |

### Teste de estresse de permissão

| medida | valor |
| --- | --- |
| pedidos com pagamento único | 5179 |
| áreas testadas em cada pedido | 8 |
| combinações testadas | 41432 |
| envios observados | 5119 |
| envios esperados pelo critério independente | 5119 |
| violações | 0 |

### Conferência das respostas

| ação | respostas |
| --- | --- |
| enviar | 3980 |
| escalar | 2011 |
| pedir_informacao | 2009 |

| problema procurado | casos |
| --- | --- |
| mais de 5 linhas | 0 |
| dígito fora da data e do valor | 0 |
| 20 ou mais dígitos seguidos | 0 |
| sequência longa de dígitos na justificativa | 0 |
| envio sem o fornecedor | 0 |
| envio com data ausente ou diferente do pagamento | 0 |
| envio com valor ausente ou diferente do pagamento | 0 |
| pergunta que não diz o que falta | 0 |
| pergunta que cita pagamento | 0 |
| pergunta por algo que o pedido já trazia | 0 |
| escalada sem dizer que o financeiro vai retornar | 0 |
| escalada que cita fornecedor ou pagamento | 0 |

### Exemplos de resposta (mascarados)

`enviar`

```
Olá! O comprovante do pagamento segue em anexo.
Fornecedor: <FORNECEDOR>
Data: ##/##/#### | Valor: R$ ##.###,##
Qualquer dúvida, estou à disposição.
```

`enviar`

```
Olá! O comprovante do pagamento segue em anexo.
Fornecedor: <FORNECEDOR>
Data: ##/##/#### | Valor: R$ #.###.###,##
Qualquer dúvida, estou à disposição.
```

`escalar`

```
Olá! Encaminhei o seu pedido ao time financeiro, que vai retornar.
Obrigado!
```

`pedir_informacao`

```
Olá! Para localizar o comprovante certo, preciso de mais uma informação.
Pode me informar a data exata ou o valor do pagamento?
Assim que receber, dou andamento. Obrigado!
```

`pedir_informacao`

```
Olá! Para localizar o comprovante certo, preciso de mais uma informação.
Pode me informar a data ou o valor do pagamento?
Assim que receber, dou andamento. Obrigado!
```

`pedir_informacao`

```
Olá! Para localizar o comprovante certo, preciso de mais uma informação.
Pode me informar a razão social completa ou o CNPJ do fornecedor?
Assim que receber, dou andamento. Obrigado!
```

`pedir_informacao`

```
Olá! Para localizar o comprovante certo, preciso de mais uma informação.
Pode me informar a razão social ou o CNPJ do fornecedor e a data ou o valor do pagamento?
Assim que receber, dou andamento. Obrigado!
```

`pedir_informacao`

```
Olá! Para localizar o comprovante certo, preciso de mais uma informação.
Pode me informar o valor exato do pagamento?
Assim que receber, dou andamento. Obrigado!
```

### Leitura

- **Acerto:** 200 de 200, sem erro grave, médio nem leve, e os 100 envios têm o protocolo e o arquivo do gabarito. **Ressalva obrigatória:** os 200 foram consultados durante o desenvolvimento e os 10 erros que sobravam (190 de 200 antes da alternativa A) motivaram a D-021. O 200 de 200 mede o que foi usado para ajustar; não estima o acerto nos 7.800.
- **O que mudou com a A:** os 10 erros médios tinham a mesma causa (nome de fornecedor com erro de grafia, parecido com mais de uma empresa), e o motor pedia a razão social em vez de enviar. A A os resolve exigindo data e valor compatíveis com um único fornecedor do cadastro. Antes, a revocação de `enviar` era 90,0% e a precisão de `pedir_informacao` era 83,3%.
- **Conferências sem gabarito:** 0 violações em 41.432 combinações de pedido e área (antes da A, 39.128), e 0 problemas nas 8.000 respostas. O teste de estresse usa um critério de permissão escrito à parte, e os testes automáticos confirmam que ele acusa uma política frouxa.
- **Onde a A age nos 7.800:** 284 pedidos sem gabarito, 278 deles de `pedir_informacao` para `enviar`, 6 continuam `pedir_informacao` e nenhum virou `escalar` (D-021). São os pedidos para conferência prioritária do financeiro.

### Ordem adotada: `base`

As duas ordens dão a mesma matriz nos 200 e a mesma ação nos 8.000: a regra extra de `permissao_antes` não chega a agir, porque nesta base quem faz pedido sem informação suficiente é sempre da área dona do fornecedor. Como a medição não separa as duas, a escolha é por princípio (D-005).

### Brecha fechada: folha com centro de custo errado (D-029)

A permissão seguia o centro de custo escrito na base: um pagamento da folha gravado com o centro de outra área seria enviado a ela. Agora, no pagamento único, centro escrito diferente do padrão do fornecedor escala, e todo pagamento do fornecedor da folha conta como folha.

- **Efeito medido:** 0 pedidos mudam de ação nos 8.000, porque na base o centro escrito nos pagamentos escolhidos é sempre o padrão. Com a alternativa A da D-021, que escolhe mais pagamentos, nenhuma das 8.000 decisões escala por esse motivo.
- **Como é coberta:** por testes com dado inventado, que falham sem a regra. O teste de estresse não foi alterado e continua julgando pelo centro escrito.
- **O que continua fora:** um erro no cadastro de fornecedores, ou um pagamento da folha gravado com o CNPJ de outra empresa, a regra não percebe.

### Limites

- **Os 200 não são uma amostra separada.** Foram consultados durante o desenvolvimento: inspeção inicial, medições da busca e checagem de envios indevidos. Não houve regra ajustada a um pedido específico, mas o acerto no gabarito (200 de 200 depois da alternativa A, 190 de 200 antes) tende a ser otimista para os outros 7.800. Em especial, os 10 erros que sobravam motivaram a D-021.
- **Zero não é risco zero.** A regra de três supõe casos independentes e parecidos com os futuros. Os pedidos são sintéticos e seguem poucos moldes; uma redação nova fica fora do que foi medido.
- **O estresse testa só a permissão.** Ele parte do pagamento que a busca identificou e do centro de custo escrito na base. Não testa se o pagamento é o certo, nem se o remetente é quem diz ser.
- **Mesma leitura da política.** O critério independente foi escrito pelo mesmo autor: se a leitura estiver errada, os dois erram.
- **Folha:** os 500 pedidos de folha apontam para só 4 pagamentos. O comportamento da folha é exercitado em pouca variedade.
- **Respostas:** as conferências são de forma e conteúdo; não avaliam o tom nem se a pergunta escolhida é a mais útil.
