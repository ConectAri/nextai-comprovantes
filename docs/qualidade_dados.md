# Qualidade dos dados

**Versão v3 (15/12/2026): comprovantes (seções 1 a 8) e pedidos (seção 9).** A seção 6 descreve a tabela única gerada por `src/nextai/parsers/`. Nas seções 4 e 9.6, cada defeito traz o que é, quantos casos, um exemplo mascarado e o **tratamento** que o código aplica hoje (corrigido, sinalizado ou descartado); o que fica para a busca e a decisão está indicado em cada linha.

- Fonte dos números: `scripts/perfilar_base.py`. O detalhe por arquivo fica em `data/processed/perfil.json`, fora do Git.
- Para reproduzir: `python scripts/perfilar_base.py`.
- Exemplos mascarados: nomes, CNPJ, contas e códigos de barras foram omitidos; protocolos aparecem pela metade. Em CNPJ, `9` representa um dígito qualquer.
- `arquivo:linha` permite conferir o caso no arquivo original. Em XML, a linha é a do início do registro.

## 1. Inventário

175 arquivos, **150.000 registros** (igual ao esperado).

| Formato | Arquivos | Layout | Arquivos com o layout | Registros |
|---|---|---|---|---|
| XML | 100 | v1 (`<pagamento>`) | 60 (50 só v1, 10 mistos) | 27.482 |
| | | v2 (`<Registro>`) | 50 (40 só v2, 10 mistos) | 22.511 |
| TXT | 50 | `;` com cabeçalho | 20 | 20.000 |
| | | `\|` sem cabeçalho | 15 | 14.999 |
| | | largura fixa (103) | 15 | 15.000 |
| Excel | 25 | 49 abas com cabeçalho (mais 9 ocultas, sem registros) | 25 | 50.008 |

| Formato | Codificação | Fim de linha |
|---|---|---|
| XML | UTF-8 (100) | LF |
| TXT | UTF-8 (27), ASCII (15), Latin-1/CP1252 (8) | LF (39); CRLF e LF misturados no mesmo arquivo (11) |
| Excel | XLSX (XML interno) | não se aplica |

Nos 8 arquivos não UTF-8, os bytes são iguais em Latin-1 e CP1252.

## 2. Reconciliação do total

| Formato | Registros |
|---|---|
| XML | 49.993 |
| TXT | 49.999 |
| Excel | 50.008 |
| **Total** | **150.000** |

- Os arquivos não têm todos o mesmo tamanho: XML 93×500 e 7×499; TXT 49×1.000 e 1×999; Excel 17×2.000 e 8×2.001. As diferenças se compensam.
- **Não são registros:** 20 cabeçalhos, 9 cabeçalhos repetidos, 98 linhas em branco e 16 rodapés nos TXT; 32 linhas `TOTAL`, 65 linhas em branco, títulos acima do cabeçalho e 9 abas `aux` nos Excel.
- **Conferência independente pelos rodapés:** a quantidade declarada bate em 16 de 16 rodapés TXT. A soma dos valores bate em 44 de 44 (12 TXT delimitados e 32 Excel; o rodapé de largura fixa só traz a quantidade). Isso valida a contagem e a leitura de valores nesses arquivos, não nos demais.
- **Por protocolo:** 147.208 protocolos distintos + 1.841 segundos registros de um mesmo protocolo + 951 registros sem protocolo utilizável = 150.000.

### Linhas que não se encaixam em nenhum layout

| Origem | Casos | Composição | Situação |
|---|---|---|---|
| XML | 431 blocos | 422 `&` sem escape, 6 tags sem fechamento, 3 registros truncados | 428 recuperados por inteiro; 3 incompletos |
| TXT | 225 linhas | 93 com delimitador faltando, 68 sobrando, 64 com largura diferente de 103 | 161 recuperadas por inteiro; 64 incompletas |

## 3. O que o dicionário de layouts não diz

- TXT têm **rodapé de controle** (`TOTAL|quantidade|soma` ou `99999999TOTAL 000001000`); Excel têm linha `TOTAL`.
- Excel usam **três famílias de nomes de coluna** (`ID/Fornecedor` em 10 arquivos, `Protocolo/Favorecido` em 10, `protocolo/data_pgto/vlr/razao_social/destino` em 5), em 17 ordens diferentes, com cabeçalho entre a linha 1 e a 5.
- XML têm três elementos raiz: `comprovantes` (50), `Lote` (40) e `lote` (10).
- Datas aparecem em 7 representações: `DD/MM/AAAA`, `DD/MM/AA`, `AAAA-MM-DD`, `DD-mmm-AAAA` (mês em português), `AAAAMMDD`, data do Excel e número serial do Excel.
- A forma de pagamento tem 12 grafias para PIX, TED e boleto; a via aparece como `1`/`2` ou `1ª via`/`2ª via`.
- Nomes com apóstrofo nas abas (`Fev-26'`) e `(cópia)` no nome do arquivo **não indicam duplicata**: abas do mesmo arquivo não compartilham nenhum protocolo, e os arquivos `(cópia)` compartilham só de 30 a 50 dos cerca de 1.980 protocolos com outros arquivos.

## 4. Anomalias

O código de cada linha é a chave em `perfil.json`. "Arq." é a quantidade de arquivos afetados (a lista completa está no JSON).

Coluna **Tratamento**, como o código faz hoje:

- **Corrigido:** o valor é normalizado e passa a ser usado; o original fica guardado em `*_original`.
- **Sinalizado:** o valor fica como veio (ou nulo, se ilegível e sem como completar), com o código em `defeitos`; a busca e a decisão tratam o caso.
- **Descartado:** a linha não é registro e fica fora da tabela, ou o registro fica na tabela mas é inelegível para envio (`elegivel_envio` falso). Nos dois casos nunca é enviado.

### 4.1 Estrutura

| Código | Descrição | Casos | Arq. | Exemplo | Tratamento |
|---|---|---|---|---|---|
| `xml_arquivo_mal_formado` | Arquivo que um parser XML comum rejeita inteiro | 10 | 10 | `export_banco_011.xml` | **Corrigido.** Ler registro a registro |
| `xml_e_comercial_sem_escape` | `&` literal no nome | 422 | 3 | `export_banco_011.xml:124` `<nome>… & …</nome>` | **Corrigido.** Escapar antes de ler |
| `xml_tag_sem_fechamento` | `<CC>` ou `<tipo>` sem fechar | 6 | 4 | `lote_202602_19.xml:203` `<CC>…<Conta …>` | **Corrigido.** Fechar a tag |
| `xml_registro_truncado` | Arquivo termina no meio do registro | 3 | 3 | `pagamentos_jul_71.xml:502` `<Registro protocolo="PAG-` | **Descartado.** Fica na tabela como incompleto; nunca é enviado |
| `txt_delimitador_faltando` | Dois campos grudados | 93 | 20 | `CNAB_0806.txt:119` `R$ 4.101,12<favorecido>` | **Corrigido.** Cortar onde os dois campos voltam a ser válidos |
| `txt_delimitador_sobrando` | Delimitador duplicado | 68 | 15 | `CNAB_0207.txt:45` `2026-07-02\|\|<favorecido>` | **Corrigido.** Remover o campo vazio extra |
| `txt_largura_diferente_de_103` | Linha cortada | 64 | 14 | `CNAB_1410.txt:368` (61 caracteres) | **Descartado.** Fica na tabela como incompleto, com o campo cortado nulo; nunca é enviado |
| `txt_cabecalho_repetido` | Cabeçalho no meio dos dados | 9 | 3 | `pagamentos_032.txt:252` | **Descartado.** Não é registro |
| `txt_linha_em_branco` | Linha vazia | 98 | 12 | `CNAB_2104.txt:27` | **Descartado.** Não é registro |
| `txt_rodape_total` | Rodapé de controle | 16 | 16 | `CNAB_0207.txt:1001` `TOTAL\|1000\|<soma>` | **Descartado.** Não é registro; usado para conferir a contagem |
| `txt_nao_utf8` | Arquivo em Latin-1/CP1252 | 8 | 8 | `CNAB_0806.txt` | **Corrigido.** Tentar UTF-8; se falhar, Latin-1 |
| `excel_cabecalho_fora_da_linha_1` | Títulos acima do cabeçalho (casos = abas) | 39 | 21 | `Controle de pagamentos v10.xlsx`, aba `Abr-26`, linha 3 | **Corrigido.** Procurar a linha do cabeçalho |
| `excel_rodape_total` | Linha de soma | 32 | 18 | `Controle de pagamentos v10.xlsx`, aba `Abr-26`, linha 1004 | **Descartado.** Não é registro |
| `excel_linha_em_branco` | Linha vazia no meio dos dados | 65 | 9 | `Pagamentos 02-2026 (cópia).xlsx`, aba `Fev-26`, linha 16 | **Descartado.** Não é registro |
| `excel_aba_oculta_auxiliar` | Aba `aux` oculta (forma e código) | 9 | 9 | `Controle de pagamentos v19.xlsx`, aba `aux` | **Descartado.** Aba oculta, sem registros |

### 4.2 Protocolo, data e valor

| Código | Descrição | Casos | Arq. | Exemplo | Tratamento |
|---|---|---|---|---|---|
| `protocolo_vazio` | Sem protocolo | 933 | 172 | `export_banco_003.xml:1201` | **Descartado.** Fica na tabela, inelegível para envio (D-010) |
| `protocolo_fora_do_padrao` | Protocolo cortado (linha truncada) | 18 | 12 | `CNAB_1410.txt:603` `PAG2026` | **Descartado.** Tratado como sem protocolo, inelegível para envio (D-010) |
| `data_vazia` | Sem data | 1.207 | 172 | `export_banco_003.xml:80` | **Sinalizado.** Não é completada; pagamento sem data em todas as cópias não é enviado (D-014) |
| `data_invalida` | Data que não existe (30/02, 31/04, mês 13, mês `xxx`) | 578 | 160 | `export_banco_005.xml:695` `30/02/26`; `export_banco_003.xml:474` `2026-13-07` | **Sinalizado.** Vira data nula, com o mesmo tratamento da data vazia |
| `data_fora_de_2026` | Ano 2016 | 151 | 92 | `export_banco_007.xml:3532` | **Sinalizado.** Data mantida; não é corrigida sozinha |
| `data_no_futuro` | Depois de 14/12/2026 (163 em 2027, 150 em 2062) | 313 | 132 | `export_banco_011.xml:1365` `2027-02-02` | **Sinalizado.** Data mantida na tabela; a busca a trata como ausente (D-023) |
| `valor_vazio` | Sem valor | 1.149 | 175 | `export_banco_003.xml:255` | **Sinalizado.** Não é completado; pagamento sem valor em todas as cópias não é enviado (D-014) |
| `valor_negativo` | Valor menor que zero | 454 | 145 | `export_banco_003.xml:2111` `-11002.24` | **Descartado.** Fica na tabela, inelegível para envio (D-013) |
| `valor_zero` | Valor zero | 323 | 132 | `export_banco_005.xml:1890` `R$ 0,00` | **Descartado.** Fica na tabela, inelegível para envio (D-013) |
| `valor_muito_alto` | R$ 500 mil ou mais (mediana: R$ 4.001,80). Pode ser legítimo | 200 | 112 | `export_banco_007.xml:3203` `1.320.817,00` | **Sinalizado.** Para revisão; não é erro comprovado |

### 4.3 Favorecido, CNPJ, centro de custo, forma e via

| Código | Descrição | Casos | Arq. | Exemplo | Tratamento |
|---|---|---|---|---|---|
| `cnpj_vazio` | Sem CNPJ | 1.720 | 174 | `export_banco_003.xml:376` | **Sinalizado.** CNPJ nulo; o comprovante só entra na busca pelo nome exato |
| `cnpj_incompleto` | Faltam dígitos | 781 | 163 | `export_banco_003.xml:782` `99.999.999/9999-9` | **Sinalizado.** CNPJ nulo (não é completado); o comprovante só entra na busca pelo nome exato |
| `cnpj_com_espaco` | Espaço depois da barra | 695 | 145 | `export_banco_003.xml:2793` `99.999.999/ 9999-99` | **Corrigido.** Remover o espaço; não conta como CNPJ exato (D-011) |
| `cnpj_com_letra_o` | Letra `O` no lugar de zero | 638 | 149 | `export_banco_003.xml:4760` `99.9O9.999/9999-99` | **Corrigido.** Trocar por `0`; não conta como CNPJ exato (D-011) |
| `cnpj_fora_do_cadastro` | 18 CNPJs que não estão na aba `fornecedores` | 1.277 | 173 | `export_banco_003.xml:4452` | **Sinalizado.** Aceitar o CNPJ; não casar por nome parecido (D-012) |
| `favorecido_sem_sufixo_societario` | Falta `Ltda`, `ME`, `EPP` etc. | 1.261 | 174 | `export_banco_003.xml:485` | **Sinalizado.** Só descreve a diferença; a chave é o CNPJ |
| `favorecido_grafia_diferente` | Erro de grafia | 1.152 | 171 | `export_banco_003.xml:573` `COMUNICACA` em vez de `COMUNICACAO` | **Sinalizado.** Só descreve a diferença; a chave é o CNPJ |
| `favorecido_outro_nome` | Nome cortado em linha truncada | 2 | 2 | `CNAB_1410.txt:368` | **Sinalizado.** Só descreve a diferença; a chave é o CNPJ |
| `favorecido_em_caixa_alta` | Tudo maiúsculo fora da largura fixa | 1.437 | 159 | `export_banco_003.xml:1935` | **Corrigido.** Nome normalizado (maiúsculas, sem acento); o original fica em `favorecido_original` |
| `favorecido_sem_cnpj_e_nome_parecido` | Sem CNPJ utilizável e nome só parecido | 37 | 30 | `export_banco_008.xml:1772` | **Sinalizado.** Não entra na busca só por nome parecido |
| `favorecido_sem_cnpj_e_nome_desconhecido` | Sem CNPJ utilizável e nome não reconhecido | 1 | 1 | `relatorio_tesouraria_8.xlsx`, aba `Abr-26`, linha 11 | **Sinalizado.** Não entra na busca só por nome parecido |
| `favorecido_vazio` / `conta_vazia` | Registros truncados do XML | 3 | 3 | `pagamentos_jul_71.xml:502` | **Descartado.** Registro truncado: incompleto, nunca é enviado |
| `centro_custo_vazio` | Sem centro de custo | 1.593 | 174 | `export_banco_003.xml:760` | **Sinalizado.** Vale o centro padrão do fornecedor se o CNPJ for exato; senão, escalar (D-011, D-012) |
| `centro_custo_grafia_variante` | Sem hífen, em minúsculas ou sem o prefixo `CC-` | 1.489 | 174 | `export_banco_003.xml:409` `CCMKT01`; `export_banco_005.xml:78` `cc-com-07` | **Corrigido.** Normalizado para `CC-AAA-NN` |
| `centro_custo_inexistente` | Código que não está no cadastro | 1.494 | 175 | `export_banco_003.xml:58` `CC-FIN-97` | **Sinalizado.** Código mantido; na decisão vale como ausente (D-011) |
| `forma_com_grafia_variada` | Difere de `PIX`, `TED`, `BOL` | 97.849 | 160 | `export_banco_003.xml:14` `Bol.` | **Corrigido.** Normalizada para PIX, TED ou BOL |
| `forma_vazia` / `via_vazia` | 64 linhas cortadas do TXT e 3 XML truncados | 67 | 17 | `pagamentos_jul_71.xml:502` | **Descartado.** Registro cortado ou truncado: incompleto, nunca é enviado |

### 4.4 Registros repetidos

| Código | Descrição | Casos | Arq. | Exemplo | Tratamento |
|---|---|---|---|---|---|
| `protocolo_repetido_copia_identica` | Mesmo protocolo, mesmos dados e via | 1.341 | 175 | `export_banco_003.xml:222` `PAG-2026-***038` | **Corrigido** na busca. Cópias viram um só pagamento (regra 3) |
| `protocolo_repetido_2a_via_com_mesmos_dados` | Original e 2ª via | 500 | 146 | `export_banco_003.xml:859` `PAG-2026-***235` | **Corrigido** na busca. Um só pagamento; vale a 2ª via (regra 3) |
| `protocolo_repetido_codigo_de_barras_diferente` | Boleto repetido com códigos de barras diferentes | 298 | 130 | `export_banco_005.xml:194` `PAG-2026-***017` | **Corrigido** na busca. Um só pagamento; o código de barras nunca é chave |

"Casos" conta protocolos; "arquivos" conta só o do primeiro registro de cada par.

Nenhum protocolo repetido tem data, valor, CNPJ, centro de custo, forma ou conta divergentes, depois de normalizados e ignorando campos vazios. O código de barras ficou fora dessa comparação.

## 5. Achados que afetam a busca e a decisão

1. **Data + valor + CNPJ nunca se repete entre protocolos diferentes** (entre os registros com os três campos legíveis). É uma boa chave quando o pedido traz os três.
2. **Nome parecido não é o mesmo fornecedor.** Entre os 18 fornecedores fora do cadastro, há nomes com até 93 de similaridade (rapidfuzz) com uma empresa cadastrada que difere em uma palavra, e 4 que diferem só no sufixo (`S.A.`, `Ltda`), sempre com CNPJ diferente. Casar por nome aproximado, sozinho, pode levar a envio indevido, inclusive com limiar 90. A lista está em `perfil.json`, chave `fornecedores_fora_do_cadastro`.
3. **Quando o centro de custo existe e o fornecedor está no cadastro, ele é sempre igual ao padrão do fornecedor** (143.217 de 143.217).

4. **Correção em relação à v0: centro de custo sem o prefixo `CC-`.** A v0 contava 463 registros como centro inexistente (ex.: `RH-01`). Com o prefixo, os 463 existem no cadastro e, nos 452 com fornecedor cadastrado, são iguais ao padrão do fornecedor. São variantes de grafia.
5. **Nomes de arquivo decompostos (NFD).** 6 arquivos têm acento guardado como letra mais sinal no disco. A tabela grava o nome em NFC, como no gabarito; sem isso, 6 dos 100 envios não seriam achados pelo nome do arquivo.

## 6. Tabela única de comprovantes

Gerada por `PYTHONPATH=src python -m nextai.parsers`, com destino em `data/processed/comprovantes.parquet` (fora do Git).

- **Linhas:** 150.000 (XML 49.993, TXT 49.999, Excel 50.008).
- **Colunas normalizadas:** `protocolo`, `data`, `valor`, `favorecido`, `cnpj`, `centro_custo`, `forma`, `conta_destino`, `via`. Cada uma tem a sua `*_original`.
- **Origem:** `formato`, `layout`, `arquivo`, `aba` (só Excel) e `linha`.
- **Controle:** `defeitos` (códigos desta página), `incompleto` e `elegivel_envio`.
- **O que não é completado:** data inválida, valor vazio e CNPJ incompleto ficam nulos. Campo atingido pelo corte de uma linha fica nulo.
- **Dado sensível:** `conta_destino` e `conta_destino_original` têm a conta completa, e o original pode ter código de barras. O arquivo exige o mesmo cuidado de `data/raw/`. O código de barras nunca vai para a coluna normalizada.

### Elegibilidade para envio (só o registro, sem avaliar permissão)

| Motivo | Registros |
|---|---|
| Incompleto ou truncado (3 XML e 64 TXT) | 67 |
| Sem protocolo (D-010) | 951 |
| Valor negativo ou zero (D-013) | 777 |
| **Elegíveis** (um registro pode ter mais de um motivo) | **148.274** |

Entre os elegíveis, 1.752 não têm data e 1.138 não têm valor. Quase nunca outra cópia do mesmo protocolo completa o dado: 1.733 pagamentos ficam sem data e 1.129 sem valor (ver D-014).

**Conferência com o gabarito (só medição):** os 100 envios são achados por protocolo e arquivo, todos elegíveis e com data e valor.

### Códigos que a extração não marca

- Do arquivo ou da aba, e não de um registro: `xml_arquivo_mal_formado`, `txt_nao_utf8`, `excel_cabecalho_fora_da_linha_1`, `excel_aba_oculta_auxiliar`.
- De linhas que não são registros: `txt_cabecalho_repetido`, `txt_linha_em_branco`, `txt_rodape_total`, `excel_rodape_total`, `excel_linha_em_branco`.
- De comparação entre registros, que fica para a busca: `protocolo_repetido_*`.

### Códigos de segurança (0 casos na base atual)

Existem para um dado novo não passar em silêncio. Nenhum aparece na base:

| Código | O que é | Casos | Tratamento |
| --- | --- | --- | --- |
| `txt_linha_irrecuperavel` | Linha TXT que não se encaixa em nenhum layout nem pode ser consertada | 0 | **Descartado.** Fica só com o protocolo, incompleta; nunca é enviada |
| `xml_registro_irrecuperavel` | Bloco XML que não pode ser consertado | 0 | **Descartado.** Fica só com o protocolo, incompleto; nunca é enviado |
| `valor_ilegivel` | Valor que não segue nenhum formato conhecido | 0 | **Sinalizado.** Valor nulo; não é completado |
| `cnpj_formato_diferente` | CNPJ escrito em formato diferente do esperado | 0 | **Sinalizado.** Fica só com os dígitos, se forem 14; não conta como CNPJ exato (D-011) |
| `conta_formato_diferente` | Conta de destino fora do padrão | 0 | **Sinalizado.** Conta nula |
| `forma_desconhecida` | Forma de pagamento que não é PIX, TED nem boleto | 0 | **Sinalizado.** Forma nula |
| `via_desconhecida` | Via que não é 1 nem 2 | 0 | **Sinalizado.** Via nula |
| `favorecido_cortado_em_40` | Nome da largura fixa cortado em 40 caracteres | 0 | **Sinalizado.** Só descreve a diferença; a chave é o CNPJ |

Arquivo com layout, coluna ou trecho não reconhecido interrompe a execução com erro, em vez de ser descartado.

## 7. Decisões que estavam pendentes

| Assunto | Registros | Decisão |
|---|---|---|
| Sem protocolo | 951 | D-010: não enviar; escalar |
| Centro de custo inexistente | 1.494 | D-011: padrão do fornecedor só com CNPJ exato |
| Fornecedor fora do cadastro e sem centro de custo | 16 | D-012: escalar |
| Valor negativo ou zero | 777 | D-013: inválido |
| Elegível sem data ou sem valor | 1.752 e 1.138 | D-014: escalar o pagamento sem data ou sem valor em todas as cópias (hipótese; implementada na busca) |

## 8. Limites desta versão

- As anomalias listadas são as que os scripts procuram; pode haver outras (por exemplo, valor ou data errados, mas plausíveis).
- A recuperação de linhas quebradas é heurística. A quantidade é conferida pelos rodapés na leitura; a soma dos valores foi conferida pelo perfilador, só nos arquivos com rodapé de soma.
- A separação entre "erro de grafia" e "outro nome" usa similaridade 85. É só descritiva: o limiar da busca é outro, definido à parte (85, com margem de 10 sobre o segundo nome e confirmação por data ou valor; D-004 e D-021, que acrescenta um segundo caminho para o nome ainda ambíguo).
- Um registro pode ter mais de um problema; os casos não podem ser somados entre linhas.

## 9. Pedidos

Gerados por `PYTHONPATH=src python -m nextai.pedidos`, com destino em `data/processed/pedidos.parquet` (fora do Git). O arquivo tem nomes, e-mails e o texto dos pedidos.

### 9.1 Inventário

| Origem | Pedidos | Identificação | Área escrita no pedido |
|---|---|---|---|
| CSV | 3.000 | nome e e-mail | coluna `area` |
| Slack (JSON) | 3.000 | nome e id_slack | não há |
| E-mail (.eml) | 2.000 | nome e e-mail | assinatura |

- **331 e-mails** têm acento no remetente sem a codificação de cabeçalho. O leitor padrão do Python corrompe o nome; o leitor repara.
- A área usada é sempre a do cadastro (24 solicitantes, D-015). Divergências entre a área declarada e a do cadastro: **0 em 5.000**.
- O gabarito entra depois da extração, na coluna `gabarito`, só para avaliação. Amostras de texto e calibrações usaram só os 7.800 pedidos sem gabarito; as conferências de formato e de identificação usaram os 8.000, sem as respostas.

### 9.2 Taxa de extração

"Com indício" é contado por um detector mais solto que o extrator (por exemplo, qualquer `R$` ou dígito com vírgula). A taxa diz que nada com indício ficou sem extrair; **não** prova que o valor extraído está certo. A correção foi conferida por amostra (30 pedidos lidos contra o texto, sem erro) e pelas medições das decisões D-016, D-018 e D-019.

| Campo | Extraídos | Base | Taxa |
|---|---|---|---|
| Fornecedor | 7.500 | 7.500 pedidos que não são de folha | 100% |
| Data (dia ou período) | 4.872 | 4.872 com indício de data | 100% |
| Valor (exato ou faixa) | 5.600 | 5.600 com indício de valor | 100% |
| Forma de pagamento | 1.045 | 1.045 que citam PIX, TED ou boleto | 100% |
| Área pelo cadastro | 8.000 | 8.000 | 100% |

Dos 7.500 fornecedores extraídos: 6.689 batem exatamente com o cadastro; 432 têm grafia parecida (similaridade 85 ou mais); 46 estão sem o sufixo e têm um único nome possível; 333 não são reconhecidos no cadastro nem nos comprovantes.

### 9.3 O que cada pedido traz

| Combinação | Pedidos |
|---|---|
| Fornecedor, dia e valor | 2.572 |
| Fornecedor e valor, sem data | 2.128 |
| Fornecedor e mês | 1.300 |
| Só o fornecedor | 1.000 |
| Folha, com período e valor | 500 |
| Fornecedor, mês e valor | 400 |
| Fornecedor e dia ("ontem") | 100 |

### 9.4 Catálogo de casos difíceis

Exemplos de pedidos sem gabarito. `<FORNECEDOR>` substitui o nome; `9` representa um dígito. Use o id para abrir o original.

| Caso | Pedidos | Exemplo | Texto mascarado | O que a extração faz | O que sobra para a busca ou a decisão |
|---|---|---|---|---|---|
| Só o fornecedor | 1.000 | `PED-0009` (CSV) | "Podem me mandar o comprovante da `<FORNECEDOR>`?" | Só o nome | Perguntar data ou valor (regra 6) |
| Grafia errada | 432 | `PED-0039` (e-mail) | "…pagamento da `<FORNECEDOR>`, de 17 de junho, uns R$ 9,9 mil." | Guarda o nome como escrito e marca | As três condições da D-004 |
| Nome sem sufixo | 46 | `PED-0902` (Slack) | "…pagamento da `<FORNECEDOR>` de maio, no valor de 99.999,99." | Guarda e marca | Completar só com candidato único |
| Nome não reconhecido | 333 | `PED-0327` (Slack) | "…pagamento da `<FORNECEDOR>` de janeiro, no valor de R$ 99.999,99." | Guarda e marca | Provável sem comprovante (regra 5) |
| Valor aproximado | 500 | `PED-0150` (e-mail) | "…paga em 1 de abril? Foi cerca de R$ 9,9 mil." | Faixa; valor exato nulo | Buscar dentro da faixa |
| Data sem ano | 3.976 | `PED-0040` (Slack) | "…para a `<FORNECEDOR>`, feito em 23/03." | Infere o ano (D-016) | Nada |
| "Ontem" | 100 | `PED-1558` (CSV) | "…pagamento da `<FORNECEDOR>` que saiu ontem." | Véspera do pedido (D-017) | Data de novembro, sem comprovantes na base |
| Só o mês | 1.300 | `PED-0206` (e-mail) | "…comprovante da `<FORNECEDOR>` referente a maio?" | Período do mês (D-018) | Pode haver vários pagamentos (regra 3) |
| Folha | 500 | `PED-0835` (e-mail) | "…folha de pagamento de 08/2026? Valor 9.999.999,99." | Sem fornecedor; `menciona_folha` | Só RH e Finanças (regra 1) |
| Mês e valor sem pagamento | 400 citam mês e valor | `PED-0834` (CSV) | "…pagamento da `<FORNECEDOR>` de abril, no valor de 99.999,99." | Extrai os dois | Ver abaixo |

**Para a busca:** nos 349 pedidos sem gabarito com fornecedor cadastrado, mês e valor, o fornecedor não tem nenhum pagamento no mês citado. Os comprovantes de 2026 vão de janeiro a outubro. A busca confirmou: os 390 pedidos sem gabarito com mês e valor que não são de folha saem como `nenhum`, assim como os 99 com "ontem" (ver `avaliacao.md`).

### 9.5 Limites

- Os pedidos seguem poucos moldes. As regras cobrem os moldes da base; uma redação nova pode não ser extraída. Nesse caso o campo fica nulo e, se sobrar número no texto, o pedido recebe `numero_nao_extraido`.
- Fornecedor escrito todo em minúsculas não é extraído.
- A base não tem pedido com dois valores, duas datas ou dois fornecedores; esses caminhos só são exercitados pelos testes.
- Os códigos de `defeitos` dos pedidos, com o tratamento de cada um, estão na seção 9.6.

### 9.6 Defeitos dos pedidos

Casos contados nos 8.000 pedidos (`pedidos.parquet`). Os exemplos são de pedidos sem gabarito: `<FORNECEDOR>` substitui o nome e o id permite abrir o original. Os 16 códigos com 0 casos existem para um pedido novo não passar em silêncio. "Pergunta" quer dizer que o pedido não filtra e cai na regra 6.

| Código | O que é | Casos | Exemplo mascarado | Tratamento |
| --- | --- | --- | --- | --- |
| `fornecedor_nao_exato_no_cadastro` | Nome diferente da razão social do cadastro: 432 com grafia parecida, 46 sem o sufixo, 333 não reconhecidos | 811 | `PED-0039`: "…pagamento da `<FORNECEDOR>`, de 17 de junho, uns R$ 9,9 mil." | **Sinalizado.** O nome fica como escrito; a busca decide com as três condições (D-004) e, se o nome continua ambíguo, pelo segundo caminho da D-021 (data e valor) |
| `data_sem_ano` | Dia ou mês escrito sem o ano | 3.976 | `PED-0040`: "…para a `<FORNECEDOR>`, feito em 23/03." | **Corrigido.** Ano inferido: a ocorrência mais recente que não passa da data do pedido (D-016) |
| `valor_aproximado` | Valor com "uns", "cerca de" ou escrito em "mil" | 500 | `PED-0150`: "…paga em 1 de abril? Foi cerca de R$ 9,9 mil." | **Corrigido.** Vira faixa de meia unidade do último dígito; o valor exato fica nulo (D-019) |
| `data_relativa` | "Ontem" (também "hoje" e "anteontem", que não aparecem) | 100 | `PED-1558`: "…pagamento da `<FORNECEDOR>` que saiu ontem." | **Corrigido.** Dia corrido anterior à data do pedido (D-017) |
| `data_atribuida_ao_ano_anterior` | Data sem ano que cairia depois do pedido e vai para o ano anterior | 0 | — | **Corrigido.** Ano anterior (D-016) |
| `data_posterior_ao_pedido` | Data citada depois da data do pedido | 0 | — | **Sinalizado.** Data mantida |
| `data_invalida` | Data que não existe, como 30/02 | 0 | — | **Sinalizado.** Data nula; pergunta |
| `data_relativa_nao_suportada` | "Semana passada", "mês passado", "dia 16", "sexta passada" | 0 | — | **Sinalizado.** Data nula; pergunta |
| `varias_datas` | Duas ou mais datas diferentes | 0 | — | **Sinalizado.** Data nula; pergunta |
| `varios_valores` | Dois ou mais valores diferentes | 0 | — | **Sinalizado.** Valor nulo; pergunta |
| `varios_fornecedores` | Dois ou mais fornecedores | 0 | — | **Sinalizado.** Fornecedor nulo; pergunta |
| `fornecedor_nao_extraido` | Nenhum fornecedor e nenhuma menção à folha | 0 | — | **Sinalizado.** Fornecedor nulo; pergunta |
| `numero_nao_extraido` | Sobrou número no texto que a extração não reconheceu | 0 | — | **Sinalizado.** Pergunta |
| `varias_formas` | Duas ou mais formas de pagamento | 0 | — | **Sinalizado.** Forma nula; a busca não usa a forma |
| `solicitante_nao_cadastrado` | E-mail ou id que não está no cadastro | 0 | — | **Sinalizado.** Sem área: o pedido escala antes de qualquer pergunta (D-025) |
| `solicitante_ambiguo` | O identificador bate com mais de uma pessoa | 0 | — | **Sinalizado.** Sem área: o pedido escala (D-025) |
| `solicitante_identificado_so_por_nome` | Pedido sem e-mail e sem id | 0 | — | **Sinalizado.** Só identifica se o nome bater com uma única pessoa (D-015) |
| `solicitante_nome_diverge_do_cadastro` | Nome do remetente diferente do cadastro | 0 | — | **Sinalizado.** Vale o cadastro (D-015) |
| `assinatura_diverge_do_cadastro` | Nome da assinatura do e-mail diferente do cadastro | 0 | — | **Sinalizado.** Vale o cadastro (D-015) |
| `area_declarada_diverge_do_cadastro` | Área escrita no pedido diferente da do cadastro | 0 | — | **Sinalizado.** Só conta a divergência; a área escrita nunca vale (D-015) |
