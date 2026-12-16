# Registro de uso de IA

Registro das ferramentas, dos prompts principais e do que foi aceito, rejeitado ou revisado manualmente. Cada sessão tem uma entrada.

Ferramentas: Claude (chat, em um Projeto) e Claude Code (no repositório).

---

## 2026-12-14. Sessão 1 (Etapa 1: preparação). Ferramenta: Claude (chat)

**Prompts (resumo):**
- Comparar Claude e Genspark para o case, com custo máximo de R$ 120 e prazo de 16/12 às 13h.
- Gerar instruções do Projeto, cronograma, ferramentas, aprendizado guiado e checklist.
- Gerar o `CLAUDE.md` do repositório.
- Ler a base e a política; conferir o site do case.
- Resolver dúvidas do enunciado sem consultar o programa (ver `DECISOES.md`).

**Aceito:**
- Claude (plano Pro) como ferramenta base, com Claude Code para executar e o chat para aprender e comunicar.
- Divisão do trabalho entre chat e Claude Code, e pipeline determinístico com LLM só como apoio.
- Leitura da política e da base como fonte das regras exatas.

**Rejeitado ou corrigido manualmente:**
- **Preço do Claude Pro:** as fontes divergiam (R$ 103 a R$ 128, com IOF e câmbio); conferi o valor no checkout em vez de confiar na estimativa.
- **Resumo das regras da política no site:** a política completa do arquivo tinha detalhes que o resumo não tinha (folha é `CC-RH-02`, centro de custo padrão do fornecedor, mesmo protocolo é o mesmo pagamento, 4 últimos dígitos); passei a usar o arquivo como fonte.
- **Grafia das colunas do `predicoes.csv`:** o resumo automático da página dizia uma coisa e o print dizia outra; conferi nos prints e decidi (D-001).
- **`.idea/` no repositório:** decidi não versionar.

**Riscos e limites das sugestões da IA:**
- O cronograma e as horas são estimativas, não medições.
- A ordem de precedência das regras é uma hipótese até ser validada nos 200 do gabarito.
- Leituras automáticas de páginas podem ser resumidas ou desatualizadas; conferir no original.

---

## 2026-12-14. Sessão 2 (Tarefa 2.1: inventário e perfilamento). Ferramenta: Claude Code

**Prompt (resumo):**
- Perfilar os 175 arquivos de comprovantes, somente leitura, comparando com o dicionário de layouts: formato, codificação, layout, contagem, linhas fora do layout, reconciliação com 150.000 e anomalias com exemplos mascarados. Sem esquema final e sem commit.

**Produzido:** `requirements.txt`, `scripts/perfilar_base.py`, `tests/test_perfilar_base.py`, `docs/qualidade_dados.md` (v0) e `data/processed/perfil.json` (fora do Git).

**Erros das primeiras versões, achados e corrigidos pela própria IA durante a sessão:**
- **Colunas do Excel:** uma terceira família de nomes não estava mapeada; cerca de 10 mil registros apareciam com campos vazios.
- **Rodapés dos TXT:** eram contados como registros (150.016 em vez de 150.000).
- **Validadores rígidos demais:** 5 linhas quebradas não eram recuperadas; a soma dos rodapés denunciou.
- **Fornecedores fora do cadastro:** eram classificados como erro de grafia de outra empresa.
- **Detecção de layout TXT:** contava o rodapé como linha de dados; um teste com arquivo pequeno pegou.

**Aceito:** o perfilador e a v0 do relatório de qualidade como ferramenta de medição, não como parser; a conferência independente pelos rodapés (quantidade e soma) para fechar os 150.000 registros.

**Rejeitado ou revisado manualmente:** as primeiras versões do perfilador, que a própria IA corrigiu (colunas do Excel, rodapés contados como registros, validadores rígidos, fornecedores fora do cadastro vistos como erro de grafia); revisei os resultados no chat antes do commit e mantive a base e as contas completas fora do terminal e do Git.

**Riscos e limites:**
- O perfilador não é o parser final; a recuperação de linhas quebradas é heurística.
- Só há conferência independente (rodapés) para quantidade e soma de parte dos arquivos.

---

## 2026-12-14. Sessão 3 (Tarefa 2.2: parsers e esquema único). Ferramenta: Claude Code

**Prompt (resumo):**
- Registrar as decisões D-010 a D-013 e atualizar a D-004.
- Criar um parser por formato e a tabela única, com valores originais e normalizados, defeitos marcados e registros incompletos inelegíveis. Gravar em Parquet, com testes e ruff.

**Produzido:** `src/nextai/` (cadastros e parsers), `pyproject.toml`, quatro arquivos de teste, `pyarrow` no `requirements.txt`, atualização de `docs/DECISOES.md` (D-014 em aberto) e `docs/qualidade_dados.md` (v1).

**Erros achados e corrigidos pela própria IA durante a sessão:**
- **Nomes de arquivo (NFD):** só 94 dos 100 envios do gabarito eram achados; com NFC, 100.
- **Centro de custo sem `CC-`:** o perfilador da sessão 2 contava 463 códigos válidos como inexistentes. Corrigido no parser e no perfilador; números atualizados.
- **Teste frágil:** um teste de documentação dos códigos por expressão regular foi removido.

**Dependência nova:** `pyarrow`, para gravar o Parquet. A primeira tentativa de instalação foi negada pelo controle de permissões do Claude Code; a mesma instalação, repetida ao fim, foi permitida.

**Aceito:**
- Recomendação da IA para a D-014: não enviar, e escalar, o pagamento sem data ou sem valor em todas as cópias (hipótese a validar no gabarito).
- Parser por formato e tabela única de 150.000 linhas, com valor original e normalizado, defeitos marcados e registro incompleto nunca enviado; D-010 a D-013 como hipóteses registradas.
- `pyarrow` como dependência nova (instalação permitida na segunda tentativa).

**Rejeitado ou revisado manualmente:** a D-014 foi aceita só como hipótese, a validar no gabarito; conferi no chat, só para medir, que os 100 envios do gabarito eram achados por protocolo e arquivo depois da correção do nome de arquivo; o teste frágil por expressão regular foi removido.

**Riscos e limites:**
- A recuperação de linhas quebradas é heurística.
- A conferência com o gabarito cobre só os 100 envios e não valida os demais registros.

---

## 2026-12-14. Sessão 4 (Tarefa 2.3: leitura dos pedidos). Ferramenta: Claude Code

**Prompt (resumo):**
- Ler os 8.000 pedidos (CSV, Slack, e-mail) para uma tabela única e extrair fornecedor, data, valor e forma, com regex e regras, sem LLM e sem decidir ação.
- Área sempre pelo cadastro; gabarito em coluna separada; medir extração e catalogar casos difíceis.

**Produzido:** `src/nextai/pedidos/`, `ler_solicitantes` em `cadastros.py`, três arquivos de teste, decisões D-015 a D-020 e a seção 9 de `docs/qualidade_dados.md`.

**Erros achados e corrigidos pela própria IA durante a sessão:**
- **Remetentes com acento:** 331 e-mails pareciam ter nome diferente do cadastro; era a leitura do cabeçalho.
- **Nome de fornecedor atravessando a frase:** um teste com "Sou do RH. Comprovante da…" mostrou que o nome capturava a frase anterior.
- **Faixa do valor aproximado:** a primeira versão usava uma unidade para cada lado; a medição contra os comprovantes mostrou que meia unidade cobre os casos.

**Método para não contaminar com o gabarito:** amostras de texto e calibrações usaram só os pedidos sem gabarito (conferências de formato e identificação usaram os 8.000, sem as respostas); a função que monta a tabela não recebe o arquivo de treino.

**Aceito:** a tabela única de 8.000 pedidos, com extração por regex e regras e sem LLM; D-015 a D-020 (área sempre pelo cadastro, ano inferido, "ontem" como a véspera, valor aproximado como faixa de meia unidade); o método que mantém o gabarito fora da extração.

**Rejeitado ou revisado manualmente:** não aceitei usar a área escrita no pedido como permissão (D-015); a faixa de uma unidade para cada lado foi trocada por meia unidade depois de medir contra os comprovantes; "ontem" como dia corrido ficou registrado como hipótese não validada (D-017); revisei no chat as taxas de extração e os casos difíceis antes do commit.

**Riscos e limites:**
- As regras seguem os moldes de redação desta base.
- A conferência de correção é por amostra; não há gabarito campo a campo.


---

## 2026-12-14. Sessão 5 (Tarefa 3.1: busca do comprovante). Ferramenta: Claude Code

**Prompt (resumo):**
- Criar `src/nextai/busca.py`: resolver o fornecedor (exato ou aproximado com candidato único, margem e confirmação), ligar por CNPJ, filtrar por data e valor, agrupar por protocolo e gravar `busca.parquet`, sem decidir ação nem checar permissão.
- Medir a identificação nos 200 do gabarito, sem ajustar para casos específicos.

**Produzido:** `src/nextai/busca.py`, `src/nextai/avaliacao.py`, centro de custo padrão em `cadastros.py`, `tests/test_busca.py`, `tests/test_avaliacao.py`, decisões D-021 a D-023 e `docs/avaliacao.md`.

**Erros achados e corrigidos pela própria IA durante a sessão:**
- **Avaliação das listas:** a primeira versão comparava a lista de protocolos do gabarito como um texto só (0 de 25) e depois contava o `...` de lista cortada como protocolo.
- **Pagamento sem data:** era ignorado em pedido só com o mês; ao passar a contá-lo, 21 pedidos com "ontem" viraram `multiplos` sem nada que conferisse. Agora ele só impede o `unico`.
- **Data no futuro:** um pagamento datado de 2062 podia ser escolhido em pedido só com o valor (nenhum caso atual).

**Ajustes feitos depois de ver o gabarito:** a D-023 (data no futuro), notada em um desacordo; é uma regra geral. A regra do nome aproximado **não** foi afrouxada para recuperar os 10 envios perdidos.

**Método:** a margem de similaridade e o teste de risco das alternativas usaram só os pedidos sem gabarito e o cadastro.

**Aceito:** busca por fornecedor (exato, ou aproximado só com as três condições), data e valor; agrupamento por protocolo com a 2ª via vencendo; decisões D-021 a D-023; medição nos 200 do gabarito.

**Rejeitado ou revisado manualmente:** não adotei as alternativas A e B da D-021 (afrouxar o nome aproximado para recuperar 10 envios); revisei código e documentos no chat, com checagem de dados pessoais e de arquivos ignorados; rodei pytest e ruff.

**Riscos e limites:**
- 120 escolhas certas em 120 no gabarito não garantem erro zero.
- A regra atual do nome aproximado deixa de enviar em casos de grafia errada (D-021, aguarda decisão).

---

## 2026-12-14. Sessão 6 (Tarefa 3.2: motor de decisão e respostas). Ferramenta: Claude Code

**Prompt (resumo):**
- Carregar área dona e `restrito` dos centros de custo; criar `politica.py`, `decisao.py` e `mascaramento.py`; gravar `decisoes.parquet`, sem gerar `predicoes.csv` nem fazer a avaliação completa.
- Precedência configurável (base e permissão antes da informação mínima), respostas curtas e guarda de segurança; escalar em qualquer dúvida.

**Produzido:** os três módulos, `area_dona` e `restrito` em `cadastros.py`, `tests/test_politica.py`, `tests/test_decisao.py`, `tests/test_mascaramento.py`, decisões D-024 a D-028 e atualização de D-005 e D-011.

**Erros achados e corrigidos pela própria IA durante a sessão:**
- **Centro desconhecido na justificativa:** a regra pura quebrava com erro; o teste que percorre todas as combinações pegou. No fluxo real não acontecia.

**Medido:** zero envio indevido nos 200 do gabarito (única consulta ao gabarito nesta sessão); as duas ordens de precedência dão a mesma ação nos 8.000 pedidos.

**Aceito:** motor de decisão com regras puras e ordem configurável; respostas de modelo fixo com guarda (regra 4); decisões D-024 a D-028; ordem base como padrão.

**Rejeitado ou revisado manualmente:** pedi a leitura literal da política sobre o time financeiro (D-025); conferi no chat, de forma independente, a matriz nos 200 do gabarito (0 envios indevidos, 190 de 200 ações iguais, os 10 restantes são envios que viraram pergunta) e as regras de segurança nas 8.000 saídas; rodei pytest e ruff.

**Riscos e limites:**
- A permissão depende só do e-mail ou id_slack do pedido; a autenticidade do remetente não é verificada.
- A pergunta sobre trocar a regra do nome aproximado (D-021) segue sem resposta; vale a regra atual.

---

## 2026-12-14. Sessão 7 (Tarefa 3.3: avaliação formal da decisão). Ferramenta: Claude Code

**Prompt (resumo):**
- Medir a decisão nos 200 do gabarito, nas duas ordens, com matriz de confusão, classes de erro e limite estatístico; sem alterar regra, limiar ou texto.
- Teste de estresse de permissão e conferência das respostas nos 8.000, sem gabarito; registrar a ordem final na D-005.

**Produzido:** seção de decisão em `src/nextai/avaliacao.py` e em `docs/avaliacao.md`, `src/nextai/conferencias.py`, `tests/test_conferencias.py`, novos testes em `tests/test_avaliacao.py`, D-005 como Adotada e a nota correspondente no `CLAUDE.md`.

**Medido:** 190 de 200 ações iguais, 0 erros graves, 10 médios; 0 violações em 39.128 combinações; 0 problemas nas 8.000 respostas.

**Mudanças em regras depois de ver o gabarito:** nenhuma. A máscara dos textos passou de `9` para `#`, só na apresentação.

**Aceito:** matriz de confusão e classes de erro nas duas ordens; limite de 95% pela regra de três; teste de estresse de permissão; conferência das respostas; D-005 como Adotada com a ordem base.

**Rejeitado ou revisado manualmente:** pedi que o critério do estresse fosse escrito à parte do motor; li os números no chat; decidi fechar a brecha da folha com uma regra geral em vez de só registrar o limite; rodei pytest e ruff.

**Riscos e limites:**
- Os 200 foram consultados durante o desenvolvimento; a medição tende a ser otimista para os demais.
- O critério independente do estresse foi escrito pelo mesmo autor do motor.
- Um pagamento da folha com centro de custo errado seria enviado à área desse centro (sem caso na base; regra geral proposta em `avaliacao.md`, não aplicada).

---

## 2026-12-14. Sessão 8 (Tarefa 3.4: geração do predicoes.csv). Ferramenta: Claude Code

**Prompt (resumo):**
- Gerar o `predicoes.csv` com os 7.800 pedidos sem gabarito, na ordem `base`, sem alterar regra, limiar ou texto.
- Preencher `protocolo` e `arquivo` no formato do treino, com opção estrita para voltar atrás; validar a saída, conferir determinismo e testar com dados sintéticos.

**Produzido:** `src/nextai/predicoes.py`, `tests/test_predicoes.py`, `predicoes.csv`, D-028 como Adotada, nota de estilo na D-001 e o comando do pipeline no `CLAUDE.md`.

**Medido:** 7.800 linhas (3.602 `enviar`, 2.237 `pedir_informacao`, 1.961 `escalar`); validação aprovada; mesmo SHA-256 em duas execuções e na cadeia refeita a partir de `data/raw`.

**Mudanças em regras ou textos:** nenhuma.

**Erro encontrado e corrigido:** a validação reaproveitava a chave de nome da busca, que apaga pontos, e deixava passar `nome.sobrenome`. Um teste sintético acusou.

**Aceito:** geração do `predicoes.csv` com 7.800 linhas na ordem `base`; formato de `protocolo` e `arquivo` seguindo o treino (D-028); validação que falha antes de substituir o arquivo; resultado reproduzível, com o mesmo SHA-256.

**Rejeitado ou revisado manualmente:** conferi no chat, de forma independente, o arquivo final (7.800 linhas, ids únicos, nenhum id do gabarito, sem e-mail, CNPJ, nome de solicitante nem sequência longa de dígitos, todo `enviar` com protocolo e arquivo); mantive o fim de linha LF mesmo com o treino em CRLF (D-001); rodei pytest e ruff.

**Riscos e limites:**
- O CSV é público e traz razão social, data e valor dos pagamentos enviados, além de protocolos e nomes de arquivo.
- `arquivo` preenchido em escaladas: só a coluna `acao` autoriza envio.
- Não há gabarito para os 7.800: a validação confere forma e segurança, não se a ação está certa.

---

## 2026-12-15. Sessão 9 (Etapa 4, parte 1: documentação do repositório). Ferramenta: Claude Code

**Prompt (resumo):**
- Escrever o `README.md` e o `docs/ARQUITETURA.md`, revisar o `docs/qualidade_dados.md` e deixar em branco, com a marca, os campos das sessões 2, 3 e 4 do registro.
- Sem alterar regra, limiar, texto de resposta nem código do pipeline; parar e avisar se o código contradisser a documentação.

**Produzido:** `README.md`, `docs/ARQUITETURA.md`, a versão v3 de `docs/qualidade_dados.md` (coluna "Tratamento" no lugar de "Proposta", códigos de segurança e defeitos dos pedidos descritos, trecho do limiar atualizado) e esta entrada.

**Conferido:** execução numa cópia limpa do repositório, com ambiente novo e a base ligada por link: instalação, pipeline completo, `pytest` (274 testes, também sem a base) e `ruff`; o `predicoes.csv` saiu com o mesmo SHA-256 do arquivo versionado, em cerca de 2 minutos.

**Mudanças em regras, limiares, textos ou código:** nenhuma.

**Aceito:** o `README.md`, o `docs/ARQUITETURA.md` e a versão v3 do relatório de qualidade (coluna "Tratamento"); a execução numa cópia limpa com o mesmo SHA-256.

**Rejeitado ou revisado manualmente:** conferi no chat os números do README com o `predicoes.csv` (3.602, 2.237 e 1.961 por ação; escaladas 1.169, 765, 25 e 2; perguntas 1.262 e 975), os testes citados na arquitetura, a árvore da base e a varredura de dados pessoais nos arquivos de texto; apontei quatro correções (custo ausente do README, seção 3.6 da arquitetura, endereço do clone e tabela parser → teste), feitas na sessão 10; o commit foi feito em três partes.

**Riscos e limites:**
- A lista dos 8 itens do case não estava no repositório nem na conversa: a tabela de entregas do README foi montada a partir do `CLAUDE.md` e dos arquivos que existem.
- A coluna "Tratamento" descreve o que o código faz hoje; ela foi conferida lendo o código, não por um teste automático.
- Python 3.11 não foi executado.

---

## 2026-12-15. Sessão 10 (Etapa 4, parte 2: estimativa de custo e correções da revisão). Ferramenta: Claude Code

**Prompt (resumo):**
- Criar `docs/CUSTO.md` (gasto no exercício, projeção para produção como hipótese, otimização e limites); no `README.md`, a tabela "Os 8 itens do case" e o endereço do repositório; na `docs/ARQUITETURA.md`, a seção 3.6 e a tabela "Parser → teste".
- Rodar `ruff format --check`, fazer uma revisão de segurança só com agregados e executar tudo de novo numa cópia limpa. Sem alterar regra, limiar, texto de resposta nem código do pipeline; parar e avisar se o código contradisser a documentação.
- Depois da revisão: acrescentar `*.parquet` ao `.gitignore`, citá-lo no README e confirmar com `git check-ignore -v`.

**Produzido:** `docs/CUSTO.md`, ajustes no `README.md` e no `docs/ARQUITETURA.md`, a linha `*.parquet` no `.gitignore` e esta entrada.

**Conferido:**
- `ruff format --check .`: sem arquivos a reformatar (o código não foi reformatado); `ruff check .` limpo; `pytest -q`: 274 testes.
- Revisão de segurança, só com contagens, nos arquivos versionáveis e nas 23 versões do histórico: nenhum nome, e-mail, id do Slack, CNPJ ou conta do cadastro; nenhum segredo; e-mails só sintéticos; a única sequência longa em hexadecimal é o SHA-256 do `predicoes.csv`, citado no README. Nada de `data/`, `.env`, `.venv/`, `*.zip` ou `*.parquet` está rastreado, e o `predicoes.csv` não está ignorado.
- Execução numa cópia limpa fora do repositório, com ambiente novo e a base ligada por link: instalação, pipeline completo, `pytest` (274, também sem a base) e `ruff`; o `predicoes.csv` gerado é idêntico, byte a byte, ao versionado (mesmo SHA-256). A cópia foi apagada depois.
- 187 links relativos entre os documentos, sem nenhum quebrado; os 21 testes citados na arquitetura existem, nos arquivos indicados.
- `git check-ignore -v` depois da mudança no `.gitignore`: parquets fora de `data/` são ignorados pela regra `*.parquet`; os de `data/processed/` continuam ignorados por `data/`; o `predicoes.csv` não é ignorado e segue rastreado.

**Mudanças em regras, limiares, textos ou código:** nenhuma.

**Mudança de configuração (não é regra nem código):** a linha `*.parquet` foi acrescentada ao `.gitignore`, ao lado de `data/` e `*.zip`. Motivo: a revisão de segurança mostrou que um parquet fora de `data/` não seria ignorado, e os parquets do pipeline guardam dados da base. Para reverter, apagar a linha. Nenhum arquivo rastreado muda de estado: nenhum parquet estava rastreado.

**Erro encontrado e corrigido na documentação:** a seção 3.1 da arquitetura dizia que a área escrita no pedido "nem é lida". O código a lê, guarda como `area_declarada` e marca a divergência com o cadastro, mas nunca a usa como permissão. O texto foi corrigido.

**Aceito:** a estimativa de custo que só usa valor informado ou medido; a tabela "Os 8 itens do case"; a tabela "Parser → teste"; a correção da seção 3.1 da arquitetura (a área escrita no pedido é lida, mas nunca vale como permissão); `*.parquet` no `.gitignore`; a execução do zero com o mesmo SHA-256.

**Rejeitado ou revisado manualmente:** conferi no chat as duas buscas do `CUSTO.md` (0 linhas) e os imports de terceiros; confirmei o valor da assinatura (R$ 110,00, sem impostos); aprovei o `*.parquet` no `.gitignore` depois da revisão; decidi manter o e-mail pessoal nos commits e não reescrever o histórico do Git.

**Riscos e limites:**
- O valor da assinatura (R$ 110,00, sem impostos) vem do autor e não foi conferido em tabela de preços. Não há valor de API: nada foi gasto nem medido.
- Nada foi medido em produção; a revisão humana dos rascunhos não está custeada.
- A tabela "Parser → teste" lista só os testes que existem: os testes do Excel usam um só conjunto de nomes de coluna.
- A revisão de segurança procura padrões e o que está no cadastro; ela não prova a ausência de qualquer dado sensível.
- O e-mail pessoal aparece nos commits públicos, por escolha; o risco é spam. O histórico foi mantido: reescrevê-lo mudaria todos os hashes e não removeria o que o GitHub já serviu.

---

## 2026-12-15. Sessão 11 (Decisão D-031: entrega da resposta ao solicitante). Ferramenta: Claude (chat)

**Prompt (resumo):**
- Pergunta: por qual caminho a decisão chegaria ao solicitante (planilha, Slack, e-mail)?
- Pedido para registrar a resposta como decisão e acrescentar o trecho à arquitetura.

**Produzido:** D-031 em `docs/DECISOES.md`, a subseção "Entrega da resposta ao solicitante" e duas linhas de tabela em `docs/ARQUITETURA.md`, e uma frase no `README.md`. Escritos pelo chat, com acesso de escrita à pasta liberado por mim durante a sessão; o Claude Code não foi usado.

**Medido:** só a estrutura dos pedidos (nomes dos campos de cada origem), sem ler conteúdo.

**Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.

**Aceito:** registrar a entrega como fora do escopo, com revisão do financeiro antes de qualquer envio; o desenho de produção como hipótese.

**Rejeitado ou revisado manualmente:** não implementar envio nem integração; não afirmar na banca que o agente responde no Slack ou na planilha; os campos de cada origem foram conferidos antes de escrever a tabela.

**Riscos e limites:**
- O desenho de produção é hipótese e não foi testado; a exportação do Slack não traz o canal.
- Só documentos mudaram: pytest e ruff não são afetados.

---

## 2026-12-15. Sessão 12 (Etapa 4, parte 3: relatório técnico por critério). Ferramenta: Claude Code

**Prompt (resumo):**
- Criar `docs/RELATORIO_TECNICO.md`, o ponto de entrada para a avaliação, com uma seção por critério (desempenho, conformidade, engenharia, IA, comunicação), resumo, mapa critério → evidência, riscos e uma tabela de números de referência com o comando de cada um.
- No `README.md`, citar o relatório na tabela de entregas e na árvore de pastas. Registrar esta sessão.
- Sem alterar regra, limiar, texto de resposta nem código do pipeline; parar e avisar se um número ou afirmação dos documentos contradisser o código ou o `predicoes.csv`; nenhum acerto estimado para os 7.800 pedidos nem horas economizadas.
- Depois da entrega: atualizar os status das decisões na `DECISOES.md`.

**Produzido:** `docs/RELATORIO_TECNICO.md`, uma linha na tabela e uma na árvore de pastas do `README.md`, os status de cinco decisões na `docs/DECISOES.md` e esta entrada.

**Conferido:**
- Todos os números do relatório foram reproduzidos por comando (os 12 comandos estão no próprio relatório, seção 7) e coincidem com o README, o `avaliacao.md`, a `DECISOES.md` e o `qualidade_dados.md`. Nenhuma divergência com o código nem com o `predicoes.csv`.
- A avaliação foi regenerada com `python -m nextai.avaliacao`: as 95 linhas de tabela saíram iguais às de `docs/avaliacao.md`.
- Contagens feitas no `predicoes.csv`: ações, regra de cada justificativa (as cinco contagens das regras 1, 2, 3, 5 e 6 mais as 25 da D-025 somam 7.800), protocolo e arquivo por ação, no máximo 4 linhas por resposta, 0 respostas com 5 ou mais dígitos seguidos fora de data e valor.
- Contagens de defeitos na coluna "Tratamento": 73 códigos, 19 corrigidos, 38 sinalizados e 16 descartados.
- Não reproduzidos por comando: os números das alternativas A e B da D-021 (284, 110 e 0 de 1.563), porque o script de medição não está no repositório (medidos na sessão 5); o valor da assinatura, informado pelo autor.
- `pytest -q`: 274 testes; `ruff check .` limpo; `ruff format --check .` sem arquivos a reformatar; verificador de links relativos e âncoras nos documentos alterados, sem nenhum quebrado.

**Mudanças em regras, limiares, textos ou código:** nenhuma.

**Mudança de documentação (não é regra nem código):** na `docs/DECISOES.md`, D-004, D-011, D-013, D-017 e D-022 passaram de "Hipótese" para "Adotada", cada uma com a hipótese que ainda falta validar (a D-004, com a medição no gabarito). A D-021 não mudou: segue como "Hipótese", à espera da escolha entre a regra atual, A e B. O código e o comportamento já eram esses; o status só passa a dizer o que o código faz.

**Aceito:** o relatório técnico por critério, com o mapa critério → evidência e a tabela de números de referência com o comando de cada um; a recusa de estimar o acerto nos 7.800 e as horas economizadas; a reclassificação dos status das decisões (de "Hipótese" para "Adotada", com a hipótese que falta validar).

**Rejeitado ou revisado manualmente:** li o relatório inteiro e reproduzi no chat, de forma independente, as contagens por regra do `predicoes.csv` (487, 4.286, 1.262, 765, 975 e 25, que somam 7.800), os 73 códigos de defeito (19, 38 e 16) e as 12 sessões; conferi que o texto não afirma acerto fora do gabarito; os números das alternativas A e B da D-021 ficaram sem comando e viraram pendência.

**Riscos e limites:**
- O relatório resume e aponta: se um documento de origem mudar, os números dele precisam ser reconferidos pelos comandos da seção 7.
- A frase sobre a principal fonte de divergência com o gabarito oculto (D-021) é uma hipótese do autor, por analogia com o treino; não foi medida nos 7.800.
- Os exemplos de resposta do relatório são sintéticos, gerados pelo código com valores inventados.
- A apresentação é presencial e fica fora do repositório; o relatório não a descreve nem estima horas.

---

## 2026-12-15. Sessão 13 (Etapa 4, parte 4: script que remede a D-021). Ferramenta: Claude Code

**Prompt (resumo):**
- Fazer só a pendência 2 da D-021: criar um script versionado que reproduza por comando (a) os pedidos sem gabarito com nome ambíguo (289; 271 com um só pagamento compatível), (b) os que as alternativas A (284) e B (110) resolveriam e (c) o teste de risco da sessão 5 (1.563 pedidos com vizinho de similaridade 85 ou mais e 0 escolhas erradas em A e em B). A escolha da D-021 fica para depois.
- Usar as definições da D-021 e da sessão 5, não a memória; se houver ambiguidade, declarar a leitura adotada e parar; se os números diferirem, não corrigir nenhum documento, mostrar a diferença e parar.
- Depois da diferença achada: reescrever o teste de risco com a leitura do script original, em uma única tentativa, rodando as duas leituras e registrando as duas; dizer de onde vem a leitura; só afirmar "reproduz" se os números esperados saírem iguais.

**Produzido:** `scripts/medir_nome_ambiguo.py` (só agregados na saída), `tests/test_medir_nome_ambiguo.py` (16 testes com dados inventados), o comando C13 e a linha correspondente na seção 7 do `docs/RELATORIO_TECNICO.md`, e a atualização das contagens (testes 274 para 290, sessões 12 para 13) no relatório e no `README.md`, que também lista o script.

**Erro da IA achado e corrigido na sessão:**
- Primeira versão do teste de risco: li "pagamento único" como `status_busca == "unico"` e "data" como dia exato. Deu 2.071 pedidos e 1.561 com vizinho, contra 2.073 e 1.563 da D-021. Nenhum documento foi alterado e a diferença foi mostrada ao autor antes de qualquer ajuste.
- A primeira versão imprimia uma linha extra, "a regra atual aceitaria 14 pagamentos errados", com rótulo errado: eram 14 casos em que o fornecedor vizinho seria aceito como nome aproximado, não pagamentos escolhidos. Foi trocada por uma medição da busca inteira (campo informativo "erros regra atual"): 0 nas duas leituras.

**De onde vem a leitura nova:** do script de medição da sessão 5 (`alternativas.py`), que ficou no diretório temporário da sessão e nunca foi versionado; o comando que o criou está no histórico da sessão 5. Antes da reescrita, rodei esse script sem alterá-lo e ele deu os números da D-021 (284, 110, 2.073, 1.563, 0 e 0). A leitura: nome exato do cadastro, pedido não de folha com data e valor, e o fornecedor tem exatamente um pagamento com data e valor compatíveis. Na alternativa A, o fornecedor aceito também precisa ter um único pagamento assim; na B, o mais parecido precisa ter 85 ou mais, margem de 10 e um único pagamento. Pagamentos de nomes pagos fora do cadastro não contam.

**As duas leituras do teste de risco (pedidos sem gabarito, A e B com a mesma definição nas duas):**

| Leitura | Pedidos testados | Com vizinho de 85 ou mais | Pagamentos errados por A | por B | Regra atual (informativo) |
|---|---|---|---|---|---|
| Anterior: `status_busca == "unico"` e dia exato com valor | 2.071 | 1.561 | 0 | 0 | 0 |
| Nova: um único pagamento com data e valor (a da D-021) | 2.073 | 1.563 | 0 | 0 | 0 |

**Conferido:**
- Com a leitura nova, os oito valores esperados saíram iguais (289, 271, 284, 110, 2.073, 1.563, 0 e 0), então o comando C13 diz "reproduz". Uma única tentativa foi feita com a leitura nova nos dados reais; o teste sintético foi escrito e passado antes dela.
- `pytest -q`: 290 testes (16 novos); `ruff check .` limpo e `ruff format --check .` sem arquivos a reformatar; SHA-256 do `predicoes.csv` inalterado (`94fdb195e59d4ee8f1ff6124bf80e06645e8ba4f78d09052b95f1f93de5470e1`); nenhum arquivo de `src/` alterado; verificador de links relativos e âncoras sem nenhum quebrado.
- A saída do script e os testes não contêm nome de fornecedor, id de pedido, e-mail nem CNPJ; do treino só são lidos os ids.

**Mudanças em regras, limiares, textos ou código do pipeline:** nenhuma. A D-021 segue como "Hipótese", à espera da escolha entre a regra atual, A e B; nenhum texto dela foi alterado.

**Aceito:** o script versionado, o teste sintético (16 testes) e o comando C13; a decisão de parar e mostrar a diferença em vez de ajustar documento ou número; a conferência do script original da sessão 5 antes de reescrever; a medição das duas leituras do teste de risco, com 0 pagamentos errados em ambas.

**Rejeitado ou revisado manualmente:** a primeira leitura do teste de risco (status único e dia exato) não reproduzia a D-021 e foi trocada pela leitura do script original, com quatro condições que impus no chat: uma única nova tentativa, medir e registrar as duas leituras, dizer de onde vem a leitura e não forçar o número antigo se não batesse. Li o script e o teste inteiros e conferi no repositório que a saída só tem contagens, que não há número residual antigo nos documentos novos e que os CNPJs dos testes são inventados. Não executei o script no chat (o ambiente do chat não tem as bibliotecas do projeto); a execução do comando C13 fica com a autora antes do commit.

**Riscos e limites:**
- O 0 em 1.563 não prova risco zero: o teste usa o nome certo do fornecedor, não um nome com erro, e só vale para esta base.
- A leitura nova é a do script original da sessão 5, que não estava versionado; a anterior, mais próxima da redação da D-021, fica impressa só para comparação. As duas dão 0 erros, mas diferem em quais pedidos entram.
- O comando C13 precisa do pipeline já rodado e da base em `data/raw/`.
- Esta sessão não decide a D-021: apenas torna reproduzíveis os números que a sustentam.

---

## 2026-12-15. Sessão 14 (Etapa 2a da D-021: adotar a alternativa A sob travas). Ferramenta: Claude Code

**Prompt (resumo):**
- Adotar a alternativa A da D-021 no código, como segundo caminho de `resolver_fornecedor`: a regra de sempre roda primeiro e só o resultado "ambiguo" tenta a A. Sem mudar `LIMIAR_NOME` nem `MARGEM_NOME`; nenhum pedido que não era "ambiguo" pode mudar de resolução; a permissão (regras 1 e 2, D-025, D-029) continua checada sobre o pagamento achado; o pedido ganha uma flag e uma justificativa com prefixo "Regra N:"; a resposta cita o fornecedor do cadastro.
- Seis travas, todas obrigatórias: gabarito (só medir, sem olhar os 10 casos), estresse de permissão, teste de risco pela função real nas duas leituras, transições só dentro dos 289 ambíguos, verificações de resposta e validação do `predicoes.csv`, testes e lint. Se uma falhasse: desfazer o código e deixar o `predicoes.csv` como estava.
- Não atualizar documentos nesta etapa, só esta sessão. Nada commitado.

**Produzido:**
- `src/nextai/busca.py`: `_aceitar_por_data_e_valor` (a A), `resolver_fornecedor` e `buscar` com o parâmetro `alternativa_a` (padrão verdadeiro; falso reproduz a regra de antes, só para medir), a flag `FLAG_POR_DATA_E_VALOR` (`fornecedor_aproximado_por_data_e_valor`) e o campo `cnpjs_de_fora` em `Fornecedores`.
- `src/nextai/politica.py` e `src/nextai/decisao.py`: o campo `nome_aproximado_por_data_e_valor` no `Caso` e a nota "Nome do fornecedor aproximado e confirmado por data e valor." ao fim da justificativa. A ação e o prefixo "Regra N:" não mudam.
- `scripts/medir_nome_ambiguo.py`: passa a medir o risco pela busca real (`buscar`) e mantém a reprodução da regra de antes, da A e da B.
- Testes: 25 novos (315 no total) em `tests/test_busca.py`, `tests/test_politica.py`, `tests/test_decisao.py` e `tests/test_medir_nome_ambiguo.py`, com dados inventados.
- `predicoes.csv` regenerado: 284 linhas mudaram.

**Definição da A adotada:** entre os nomes do universo com similaridade 85 ou mais, aceita-se se exatamente um deles tem pagamento com data **e** valor compatíveis, esse fornecedor está no cadastro e tem um único pagamento assim. Leitura adotada onde a frase e o script divergiam: o pagamento de um nome pago **fora do cadastro** também conta como concorrente (se um deles tem pagamento igual, a A recusa e o pedido continua ambíguo), embora nunca seja aceito. É a leitura mais segura (na dúvida, perguntar); o script foi alinhado a ela. Nesta base as duas leituras dão 284.

**Travas (resultado):**
1. Gabarito: matriz 100/50/50 só na diagonal (`enviar` 100 de 100, `escalar` 50 de 50, `pedir_informacao` 50 de 50). Erros graves 0, médios 0, leves 0. Limite superior de 95% de 3,0% para envio indevido. Antes: 190 de 200, com 10 erros médios.
2. Estresse de permissão: 5.179 pedidos com pagamento único × 8 áreas = 41.432 combinações; 5.119 envios, igual aos 5.119 esperados; 0 violações. Antes: 4.891 pedidos, 39.128 combinações, 4.831 envios.
3. Teste de risco pela função real (`buscar`), sem o fornecedor certo: 0 pagamentos errados nas duas leituras (anterior: 2.071 testados, 1.561 com vizinho; nova: 2.073 e 1.563). A reprodução do C13 segue valendo: regra de antes 289 e 271, A 284 (reimplementação e busca real), B 110.
4. Transições: 294 pedidos resolvidos pela A (284 sem gabarito e 10 com gabarito), todos entre os 299 ambíguos de antes (289 sem gabarito e 10 com). Nenhuma coluna da busca mudou em nenhum dos 7.701 pedidos que não eram ambíguos nem nos 5 que a A não resolveu. Nas decisões, só mudaram os 294; as outras 7.706 linhas ficaram idênticas nas seis colunas. Nenhuma mudança de ação fora dos ambíguos.
5. Doze verificações de resposta: 0 problemas; ordens de precedência: 0 de 8.000 diferentes; validação do `predicoes.csv` passou; respostas com no máximo 4 linhas, 0 reprovadas pela guarda e 0 com 5 ou mais dígitos seguidos fora de data e valor; as 278 respostas de envio citam o fornecedor do cadastro e nenhuma o nome escrito no pedido.
6. `pytest -q`: 315 passam; `ruff check .` e `ruff format --check .` limpos. Cada teste novo da A foi conferido quebrando a A de propósito (aceitar nome com dois pagamentos, ignorar o concorrente de fora, aplicar a A em folha): o teste certo falhou em cada caso.

**Transições nos 7.800 (sem gabarito), dos 284 resolvidos pela A:** 278 passaram de `pedir_informacao` para `enviar` (regra 2) e 6 continuam `pedir_informacao` (regra 3, por haver outro pagamento possível); **0 viraram `escalar`**. No gabarito, os 10 resolvidos passaram de `pedir_informacao` para `enviar`, que é o que o gabarito diz. O `predicoes.csv` foi de 3.602 / 2.237 / 1.961 para 3.880 / 1.959 / 1.961 (`enviar` / `pedir_informacao` / `escalar`), com o novo SHA-256 `f6be1dc0733aab91d09d66a400840c99652f5c19096f0353fe94877a1ef85fb0`. Pelas justificativas: Regra 1 487 (292 enviar e 195 escalar), Regra 2 4.564 (3.588 enviar e 976 escalar), Regra 3 984, Regra 5 765, Regra 6 975 e D-025 25, somando 7.800; 284 justificativas trazem a nota do nome aproximado. O pipeline completo foi regerado (parsers, pedidos, busca, decisão, predições e avaliação) e o arquivo saiu idêntico ao gerado antes à parte.

**Erro e ajuste durante a sessão:**
- Uma comparação minha entre a busca de antes e a de depois indicou 7.654 pedidos "diferentes". Era artefato: no pandas, vazio é diferente de vazio. Refeita tratando vazios como iguais, deu 0. Não foi aceita sem a segunda checagem, que bateu com a comparação exata do `predicoes.csv` (284 linhas, todas entre os resolvidos).
- O teste `test_dois_nomes_parecidos_nunca_viram_unico` descrevia o comportamento de antes (um só dos dois Zyxo com pagamento compatível ficava ambíguo). Com a A isso deixou de ser verdade; o teste foi trocado por versões que dizem o que a A aceita e o que recusa, e o caso original continua coberto: com os dois nomes com pagamento compatível, o pedido segue ambíguo.

**Mudanças em regras, limiares, textos ou código do pipeline:** o código do pipeline mudou (a A e a nota da justificativa); `LIMIAR_NOME`, `MARGEM_NOME`, as regras da política e os textos de resposta não mudaram.

**Documentos não atualizados nesta etapa (ficam para a 2b):** a D-021 e a D-004 em `docs/DECISOES.md` ainda dizem que a A não foi adotada; o `README.md` e o `docs/RELATORIO_TECNICO.md` ainda citam 290 testes e os números de antes (3.602 / 2.237 / 1.961, SHA-256 `94fdb195…`, 190 de 200, estresse de 4.891 pedidos); `docs/avaliacao.md`, `docs/ARQUITETURA.md`, `docs/CUSTO.md` e `docs/qualidade_dados.md` podem citar os mesmos números. Até a 2b, esses documentos não batem com o `predicoes.csv`.

**Aceito:** a alternativa A como segundo caminho da busca, sob as seis travas, com a flag e a nota na justificativa; os 25 testes novos; o novo `predicoes.csv` (3.880 / 1.959 / 1.961); a correção que o Claude Code fez da própria comparação (artefato do pandas, vazio contra vazio) depois da segunda checagem.

**Rejeitado ou revisado manualmente:** nada foi rejeitado. A decisão de adotar a A foi da autora, por recomendação do chat, com a condição de que o 200 de 200 no gabarito não fosse apresentado como prova de acerto fora dele. Conferi no chat, pelo arquivo e sem rodar o pipeline: 7.800 linhas, mesmos ids e mesma ordem do arquivo anterior; 284 linhas diferentes, sendo 278 de `pedir_informacao` para `enviar` e 6 que seguem `pedir_informacao`, nenhuma para `escalar`; nas 278, protocolo e arquivo preenchidos, protocolo único e prefixo "Regra 2:"; a nota do nome aproximado aparece nas 284 justificativas e só nelas; 0 respostas com mais de 5 linhas, 0 com 5 ou mais dígitos seguidos e 0 com arroba; SHA-256 igual ao informado; as contagens por ação e por regra somam 7.800; nenhum import novo de terceiros nem leitura de ambiente; e-mails e CNPJs dos testes são inventados.

**Riscos e limites:**
- Os 200 do gabarito foram consultados durante o desenvolvimento e agora saem todos certos: os 10 erros que sobravam eram exatamente o custo da regra antiga (D-021). Isso não estima o acerto nos 7.800 e não prova que a A é segura fora do gabarito.
- A confirmação da A é por data e valor extraídos do texto livre; uma extração errada de um dos dois pode confirmar o fornecedor errado. O teste de risco usa o nome certo do fornecedor (não um nome com erro) e 0 em 1.563 não prova risco zero.
- A A envia 278 comprovantes que antes eram perguntas. Quem consome o `predicoes.csv` como envio automático ganha 278 envios a mais, sempre depois da checagem de permissão sobre o pagamento achado.
- O concorrente de fora do cadastro só conta se tem pagamento com data e valor iguais; um concorrente de fora sem pagamento no período não impede a A.
- A volta atrás é simples: `alternativa_a=False` em `resolver_fornecedor` (ou reverter o commit) devolve a regra de antes; o `predicoes.csv` anterior tinha o SHA-256 `94fdb195e59d4ee8f1ff6124bf80e06645e8ba4f78d09052b95f1f93de5470e1`.

## 2026-12-15. Sessão 15 (Etapa 2b da D-021: atualizar documentos e números para a alternativa A). Ferramenta: Claude Code

**Prompt (resumo):**
- Atualizar todos os documentos para o estado já commitado (a alternativa A adotada), sem mudar código, regra, limiar, texto de resposta nem `predicoes.csv`. Nada commitado.
- Conferir cada número pelo comando (seção 7 do relatório técnico, mais C13), refazer as seções do relatório citadas, acompanhar todo "200 de 200" ou "190 de 200" da ressalva (os 200 foram consultados, os 10 erros motivaram a D-021, isso não estima o acerto nos 7.800), e classificar cada ocorrência dos números antigos como histórica ou desatualizada.
- Rodar verificador de links e âncoras, `pytest`, `ruff` e a varredura de segurança. Sem estimativa de acerto nos 7.800 e sem horas economizadas.

**Produzido (só documentos):**
- `docs/DECISOES.md`: D-021 reescrita como "Adotada" (a A como segundo caminho, travas, efeito medido 278 / 6 / 0, riscos, reversão), nota na D-004, números novos na D-005, D-026, D-028 e D-029, e a recomendação de revisão prioritária na D-031.
- `README.md`, `docs/avaliacao.md` (tabelas copiadas do arquivo gerado por `nextai.avaliacao`; prosa e seção 3 reescritas), `docs/ARQUITETURA.md` (segundo caminho, camada nova, alternativas B e regra única, ponto de intervenção "conferência prioritária"), `docs/RELATORIO_TECNICO.md` (resumo, 1.1 a 1.4, 2.1 a 2.4, 3, 4.1, 4.3, 6 e 7, com o comando novo C14), `docs/qualidade_dados.md` e `CLAUDE.md` (a A como segundo caminho).
- `docs/CUSTO.md` não precisou mudar: não cita número nem regra que mudou (o "110" que a busca achou é o preço da assinatura).

**Números reconferidos por comando antes de escrever** (C1 a C13, mais a contagem da seção 3): 315 testes; `ruff` limpo; SHA-256 `f6be1dc0…f85fb0`; 3.880 / 1.959 / 1.961; regras 487 / 4.564 / 984 / 765 / 975 / 25; C13 "reproduz"; C11 5 ambíguos (3 / 2); C12 99; C9 14 antes desta entrada; estresse 5.179 / 41.432 / 5.119; gabarito 200 de 200.

**Erros meus achados e corrigidos na sessão:**
- Escrevi no README que o pipeline refeito com a A levou "cerca de 1 min 18 s". Os logs da rodada não têm tempos e eu não tinha medido isso; o número foi tirado antes da entrega e o README diz que a execução do zero numa cópia limpa não foi repetida com a A.
- Na seção 3 do `avaliacao.md` (tabela escrita à mão, não gerada pelo código), minha primeira contagem não reproduziu a divisão entre "Mês e valor" e "Competência da folha e valor" do arquivo de antes. Só aceitei os números novos depois de o classificador reproduzir o baseline linha por linha (4.771 / 1.264 / 790 / 975 e a divisão dos 790). O critério que o reproduz foi deduzido por mim, não lido de um script do repositório: pedido de folha com valor e sem o defeito `data_sem_ano` vai para "Competência da folha e valor"; com o defeito, para "Mês e valor". A nota sob a tabela diz isso.

**Mudanças em regras, limiares, textos ou código do pipeline:** nenhuma. `src/`, `tests/`, `scripts/` e `predicoes.csv` ficaram como estavam.

**Aceito:** a atualização dos documentos para a alternativa A (D-021 como "Adotada", README, avaliação, arquitetura, relatório técnico, qualidade de dados e CLAUDE.md); o comando C14; o rótulo "antes da A" em cada número antigo que ficou; a ressalva do 200 de 200 repetida onde o número aparece; a correção que o Claude Code fez de si mesmo ao tirar do README um tempo de execução que não tinha medido.

**Rejeitado ou revisado manualmente:** nada foi rejeitado. Conferi no chat: o `predicoes.csv` segue com o mesmo SHA-256 do commit; as contagens por regra somam 7.800 (4.564 + 487 + 984 + 765 + 975 + 25) e as perguntas da regra 3 fecham (981 por vários pagamentos mais 3 por nome ambíguo, 984); cada ocorrência de número antigo está marcada como "antes"; varredura dos oito documentos alterados sem e-mail, sequência longa de dígitos (a única é o rodapé de exemplo `99999999TOTAL`, que já existia), token nem CRLF; 0 links relativos quebrados. Dois limites aceitos e registrados: a tabela da seção 3 do `avaliacao.md` foi recalculada à mão com um classificador que não está no repositório, e a execução do zero numa cópia limpa não foi repetida com o código da A (fica para a conferência final, a partir de um clone do GitHub).

**Riscos e limites:**
- Os números novos vêm do estado commitado; se o código ou o `predicoes.csv` mudarem, a seção 7 do relatório precisa ser refeita pelos comandos.
- A seção 3 do `avaliacao.md` não é gerada: é uma tabela recalculada à mão com um classificador que não está no repositório. Os totais e a divisão dos 790 batem com o arquivo de antes, mas ela pode divergir de uma futura regeneração.
- A cópia limpa não foi repetida com o código da A: o tempo de execução e a igualdade do SHA-256 nessa condição são os de antes da A.

## 2026-12-15. Sessão 16 (Primeira impressão do README). Ferramenta: Claude Code

**Prompt (resumo):**
- Melhorar a primeira impressão do `README.md` sem mudar conteúdo técnico, regra, código nem números, e sem commitar. Só o `README.md` e esta sessão no registro; não criar nem baixar imagens (`docs/img/` existe e está vazia).
- Topo com título, uma frase e badges estáticos sem números que envelheçam (Python 3.11+, pipeline sem LLM, dados fictícios, licença lida do `LICENSE`); bloco "Em 30 segundos" com o problema, as três ações em tabela curta e o resultado principal, só com números já existentes e a ressalva dos 200 ao lado; seção "Como o agente decide" com o diagrama Mermaid dado, a legenda pedida e só o comentário HTML da imagem futura; índice com âncoras que funcionem.
- Manter todas as seções, a tabela dos 8 itens e o passo a passo; não remover ressalva; sem emojis; sem número ou afirmação nova; validar o Mermaid só se o mermaid-cli já estivesse instalado.

**Produzido:**
- `README.md`: frase de abertura e quatro badges estáticos do shields.io (o da licença, MIT, aponta para o `LICENSE`, cujo tipo li no arquivo); seção "Em 30 segundos" (problema, tabela das três ações com a distribuição do `predicoes.csv`, e o resultado principal); índice; seção "Como o agente decide" com o diagrama e a legenda; e o comentário HTML da imagem do fluxo. Só linhas adicionadas: nenhuma linha existente foi removida ou alterada.
- Todo número do bloco novo já estava no README (3.880 / 1.959 / 1.961 e percentuais, 41.432 combinações, 200 de 200, 190 de 200, 150.000) e na seção 7 do relatório técnico.

**Verificações:** verificador de links relativos e âncoras sem nenhum quebrado (inclui os 20 itens do índice); `ruff format` sem alterações; LF, sem sequências de 9 ou mais dígitos, e-mail, CNPJ, chave ou token no trecho novo. O diagrama **não foi renderizado**: o `mermaid-cli` não está instalado e, como o pedido mandava, nada foi instalado; a sintaxe é a do pedido, colada sem ajuste.

**Pontos que o autor deve saber:**
- O badge "Python 3.11+" é o mínimo declarado; o README diz, em "Requisitos", que o projeto só foi executado em 3.14.6 e **não foi testado em 3.11**. A ressalva continua no texto.
- O diagrama é simplificado, como diz a legenda. Em relação à D-005, ele manda para `pedir_informacao` todo caso com mais de um pagamento possível; na ordem real, vários pagamentos sem permissão para nenhum deles escalam (D-026), e o solicitante de Finanças fora da folha também escala (D-025). A busca aparece antes da checagem do cadastro por clareza visual, não pela ordem de execução.
- A nota sobre o "teste de estresse" no bloco de 30 segundos repete o que já estava em "Resultados medidos"; o teste só confere permissão, não se o pagamento escolhido é o certo (`docs/avaliacao.md`, Limites).

**Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.

**Aceito:** o topo com frase e badges, o bloco "Em 30 segundos" com a ressalva dos 200 ao lado do 0 erros graves, o índice e o diagrama Mermaid; o aviso do Claude Code de que o diagrama não foi renderizado e de que o badge de Python diz o mínimo declarado, não o testado.

**Rejeitado ou revisado manualmente:** nada foi rejeitado. Conferi no chat: o diff só tem linhas adicionadas; os números do bloco novo batem com o README e com a seção 7 do relatório (3.880 / 1.959 / 1.961, 49,7% / 25,1% / 25,1%, 41.432, 200 de 200, 190 de 200); as 25 âncoras internas apontam para títulos que existem; a licença MIT confere com o arquivo LICENSE; sem e-mail, sequência longa de dígitos nem CRLF. Revisei a legenda do diagrama para citar as duas exceções que o Claude Code apontou (D-026 e D-025), de modo que o texto não prometa mais simplicidade do que o código tem. O diagrama só pode ser validado depois do push, olhando a página do repositório no GitHub.

---

## 2026-12-15. Sessão 17 (README visual, nome do agente, Gamma e apresentação). Ferramenta: Claude (chat)

**Prompts (resumo):**
- Sugerir um nome para o agente "com a cara do programa" (a IA propôs, entre outros, NextPass, NextProof, AgentNext e NextAgent; o autor testou também AgentFinance, Agent Next AI e Agent Group).
- Gerar um prompt para o Gamma desenhar o fluxo do agente (pedido, leitura, busca, regras da política e os três resultados), em fundo escuro, tons de lilás e cores do site do case.
- Depois de ver o README no GitHub (o Mermaid ficou grande e simples), melhorar a página: banner, regras menos embolada e um desenho da evolução do projeto no estilo do Git, em lilás escuro.
- Reescrever o topo para contar a história do case em linguagem simples, recolher os detalhes de execução e citar a página de origem do desafio.
- Montar a apresentação para a banca em PowerPoint (10 slides, linguagem de negócio, roteiro de 15 minutos nas notas do orador), com os números da seção 7 do relatório técnico e o impacto em horas como cenários de hipótese.

**Produzido:**
- `docs/img/fluxo-agente.png` (Gamma, plano gratuito; o selo "Made with Gamma" ficou na imagem).
- `docs/img/banner.svg` e `docs/img/evolucao.svg`: desenhos originais, gerados por código no chat, com emblema próprio (sem o logo do Grupo OLX); a linha do tempo usa hashes de commits reais, lidos do `git log`.
- `README.md`: banner; seção "O case em 30 segundos" em linguagem simples, com caixas coloridas do GitHub; tabela "Ordem das regras" no lugar do Mermaid e da legenda longa; seção "Como o projeto evoluiu"; detalhes de execução em blocos recolhíveis; link do enunciado em "De onde vem o desafio".
- `docs/CUSTO.md`: linha do Gamma (R$ 0,00) e nota sobre os desenhos.
- Apresentação em PowerPoint, **fora do repositório** (de propósito): 10 slides e o roteiro de cada um nas notas do orador.

**Verificações:** renderizei o Mermaid no meu ambiente (mermaid 12.4.1 e Chrome sem interface) para ver o layout; os dois SVGs, convertidos em imagem e olhados antes de entrar; links relativos e âncoras (31, nenhuma quebrada); números do topo contra o texto anterior (3.880 / 1.959 / 1.961, 41.432, 200 de 200 com a ressalva em todas as ocorrências); LF, sem e-mail nem sequência de 9 ou mais dígitos. Não consegui ver a página renderizada no GitHub: quem conferiu foi o autor. No deck, validei o arquivo, olhei cada slide em imagem e comparei o texto com a seção 7 do relatório (nenhum número de antes da alternativa A) e com a ressalva dos 200, que está no slide dos resultados.

**Pontos que o autor deve saber:**
- A tabela "Ordem das regras" resume a D-005 com as exceções principais (D-025, D-026, D-029); a ordem completa e as travas estão na D-005 e em `ARQUITETURA.md`.
- A linha do tempo mostra marcos escolhidos, não todo o histórico.
- A cena "no financeiro de uma empresa grande, alguém pede..." é uma ilustração para quem não conhece o case, não um dado medido.
- **Slide de impacto em horas:** nenhum número é medido, exceto o tamanho do lote (7.800) e a divisão entre as ações. Os cenários de 3, 5 e 8 minutos por pedido e de 1 minuto para conferir cada rascunho são **premissas minhas**, escritas no slide, porque o autor não tinha um tempo real do financeiro. A conta é conservadora: as 1.961 escaladas continuam inteiras com o financeiro. A economia só existe se a conferência for mesmo rápida, e isso só um piloto mede.
- Os dois SVGs chegaram à pasta com um bloco de metadados de procedência do conteúdo (Content Credentials), acrescentado automaticamente pela plataforma. Li o conteúdo: diz que o arquivo foi gerado pelo Claude a pedido de um usuário e não traz dado pessoal. Mantive.

**Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.

**Aceito:** o fluxo do Gamma na segunda tentativa (com as cores do case); o banner, a tabela das regras e a linha do tempo; a decisão do autor de **não dar nome ao agente**; a história do topo e os blocos recolhíveis.

**Rejeitado ou revisado manualmente:**
- **Nomes:** os da primeira lista (Aval, Via, Guarda, Chancela, Selo) foram recusados pelo autor por não lembrarem o programa. NextPass foi descartado depois de uma busca na web achar uma marca ativa com o mesmo nome; AgentNext, por ser produto de uma empresa de IA para bancos; AgentFinance, Agent Next AI e Agent Group, por serem genéricos ou iguais ao nome do programa. A busca foi por nome na web e **não é consulta de marca**: só valeria consultar o INPI se houvesse produção. O autor decidiu ficar sem marca.
- **Mermaid:** o diagrama da sessão 16 foi trocado. Vi o resultado no GitHub (blocos grandes, pouca cor) e testei uma versão compacta: o layout automático saiu em escada, que eu não controlo. Fiquei com a imagem do Gamma e a tabela.
- **Gamma, primeira tentativa:** tema bege, texto denso, setas sobrepostas; o autor rejeitou. Na segunda, ficaram no PNG os rótulos "(verde)", "(amarelo)" e "(laranja)" e uma seta solta; o autor preferiu manter.
- **Deck:** o primeiro render tinha o título da capa sobre o subtítulo, uma lista do último slide passando do cartão e uma etiqueta do exemplo ("sem protocolo") que não cabe num pedido; corrigi antes de entregar.
- Corrigi o texto do Claude Code da sessão 16 que dizia "sem emojis": a tabela das regras e a das ações usam quadrados coloridos, a pedido do autor.

**Continuação da sessão 17 (madrugada e manhã de 16/12, no mesmo chat):**

**Prompts (resumo):**
- Descrição e tópicos do About do GitHub; uma imagem do Gamma que comparasse as duas execuções medidas (primeiro com cartões de texto, depois com relógio digital e ampulheta); recolher "O que foi implementado" e "O que ficou fora de escopo" em listas suspensas; desenhar a estrutura da base; incluir os comandos de Windows.
- Ajustes na apresentação: identificação da autora na capa, ETL, demonstração em Streamlit, slide final com o uso de IA, animações no PowerPoint, fundo mais moderno e um roteiro de fala por slide (em Word e nas notas do orador).
- Melhorar a frase do ambiente de teste e checar o README contra os 8 itens do case.

**Produzido:**
- `docs/img/tempo-execucoes.png` (Gamma, plano gratuito) e `docs/img/base-estrutura.svg` (desenho original, gerado por código).
- No `README.md`: dois blocos recolhíveis, comandos de Windows (declarados como não testados), o ambiente em que foi executado, a explicação da grafia das colunas do `predicoes.csv`, o quadro do que cada teste comprova e o mapa das pastas que o case pede.
- `data/README.md` e, no `.gitignore`, a regra `data/*` com a exceção `!data/README.md`: a pasta de entrada passa a aparecer no GitHub, sem a base.
- Um resumo "Em um minuto" no topo de `docs/ARQUITETURA.md`, porque o case pede um documento curto.
- Apresentação, **fora do repositório**: 10 slides com transição e animações nativas, fundo novo e o roteiro de fala nas notas do orador, mais um roteiro em Word.

**Verificações:** no README, LF, blocos recolhíveis balanceados (7 abertos e 7 fechados), âncoras, arquivos citados existentes, nenhum e-mail e nenhuma sequência de 9 ou mais dígitos; no Git, `git check-ignore` confirmando que a base e as saídas intermediárias continuam ignoradas e só o `data/README.md` entra. Na apresentação, o validador de PPTX sem erros; as animações lidas de volta pelo LibreOffice (3, 3, 2 e 2 cliques nos slides 2, 3, 6 e 7); o texto dos slides idêntico entre as versões; as notas somando 15:00; as palavras de cada fala contra o tempo do slide, a 135 palavras por minuto. **Não abri o PowerPoint de verdade**: animações e fundo foram conferidos só por esses meios. Os comandos de Windows e o Python 3.11 seguem sem execução.

**Pontos que a autora deve saber:**
- A descrição e os tópicos do About **não foram aplicados pela IA** (o token do ambiente era inválido e o navegador não estava logado no GitHub): a autora cola o texto.
- Os números de impacto em horas dos slides e do roteiro continuam sendo premissas, não medições.
- O `predicoes.csv` fica na raiz, e não numa pasta `resultados/`, para ser achado de imediato; o README mapeia as pastas do case.

**Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.

**Aceito:** o fundo escuro com acabamento de vidro fosco, as animações com cliques nos slides 2, 3, 6 e 7, o roteiro por slide, o quadro de testes e o mapa de pastas no README.

**Rejeitado ou revisado manualmente:**
- A primeira imagem do Gamma (cartões de texto, sem desenho do tempo) foi recusada pela autora; a segunda, com relógio digital e ampulheta, foi aceita.
- A versão de 12 slides (identificação e agradecimento como slides extras) não foi adotada por causa do limite de 10 slides do case; a identificação foi fundida à capa.
- A autora pediu para não destacar "sem LLM" na apresentação e retirou a expressão de um parágrafo do README; o fato continua na arquitetura e no custo.
- Corrigi uma frase minha, "o projeto roda em qualquer terminal", que contradizia o próprio README (o Windows não foi testado).
- Mantive as cores do programa (roxo, verde-limão e laranja) em vez de trocar por preto e dourado.

**Acréscimo de 16/12, perto das 11h (mesmo chat):**
- **Pedido da autora:** explicar em linguagem não técnica por que o pipeline não usa LLM, e criar uma legenda para os códigos `D-0xx` que apareciam soltos no README.
- **Produzido:** no item "LLM no pipeline" do README, três motivos em palavras simples (mesmo pedido, mesma resposta; um LLM pode "completar" o que não sabe; dá para explicar cada decisão), com o que isso muda na prática e o papel possível de um LLM no futuro. Uma seção "Legenda das referências" com as 13 decisões citadas no README e as 6 regras da política, ligada ao índice e a um aviso no início.
- **Verificações:** a afirmação de que cada decisão traz a regra aplicada foi conferida no `predicoes.csv` (a coluna `justificativa` cita a regra nas 7.800 linhas); todas as âncoras da legenda existem em `docs/DECISOES.md` e no README; todo código `D-0xx` citado no README está na tabela; LF, nenhum e-mail e nenhuma sequência de 9 ou mais dígitos.
- **Limite da sugestão da IA:** os textos "em palavras simples" são resumos meus das decisões; a fonte que vale é `docs/DECISOES.md`, e a autora deve conferir se concorda com a leitura de cada linha.
- **Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.
- **Ajustes seguintes, a pedido da autora:** a tabela de decisões da legenda virou bloco recolhível, e a legenda ganhou uma frase explicando por que os números de decisão saltam (só as citadas aparecem; a D-030 está reservada). A autora escolheu essa opção entre duas que apresentei.

**Revisão final do README contra o case (16/12, por volta das 11h40, mesmo chat):**
- **Pedido da autora:** reler o README contra a página do case e o PDF dela, ver se faltava algo, tornar tabelas recolhíveis e dar um passo a passo para testar o projeto na máquina dela.
- **Produzido:** aviso "Sem a base à mão?" no começo de "Como rodar do zero"; blocos recolhíveis "Como saber que deu certo" (três conferências, incluindo o SHA-256) e "Se algo der errado" (erros que reproduzi num clone limpo); as tabelas "O que os 315 testes comprovam" e "O que o repositório entrega" passaram a ser recolhíveis; o texto sobre o Python 3.11 foi atualizado (README, `docs/DECISOES.md` D-008 e `docs/RELATORIO_TECNICO.md`).
- **Verificações feitas pela IA:** a página do case não mudou em relação ao PDF de 14/12; num clone limpo do GitHub (último commit então publicado), em Linux e sem a base, `pytest` (315 passaram) e `ruff check` e `ruff format --check` passaram em Python 3.11, 3.12 e 3.13; o `predicoes.csv` publicado tem 7.800 linhas, 3.880 / 1.959 / 1.961 por ação e o mesmo SHA-256 do arquivo local; o `grep` de SDK, rede e chaves da seção 1.1 de `docs/CUSTO.md` não achou nenhuma linha.
- **Limites:** esses testes rodaram no ambiente em nuvem da ferramenta de IA, e não na máquina da autora; o pipeline completo sobre a base **não** foi executado por mim (a base só existe na máquina dela). Os registros anteriores que dizem "3.11 não foi executado" eram verdadeiros na data em que foram escritos; a conferência acima os atualiza só para a suíte de testes.
- **Mudanças em regras, limiares, textos de resposta ou código:** nenhuma.
- **Gravação de evidência:** a autora gravou o passo a passo de execução do zero e o anexou a uma Release do GitHub (`v1.0`), e não ao histórico do Git, porque o arquivo é grande e todo clone o baixaria; o README aponta para a Release. Ela criou e publicou a Release (a IA não tinha acesso ao GitHub) e escolheu esse caminho entre três que apresentei. A IA não assistiu ao vídeo e por isso o README não afirma o que aparece nele.
- **Imagem da linha do tempo:** a autora pediu para atualizá-la com os hashes. Acrescentei uma sexta fase, "fechamento", com quatro commits de 16/12 (`f106df5`, `295c7f5`, `4b30ed2` e `a66fc31`); conferi com `git cat-file` que os 18 hashes da imagem existem no histórico, e a IA renderizou o SVG para checar o visual. Os commits seguintes a esses não aparecem na imagem, que diz que mostra só os marcos.
