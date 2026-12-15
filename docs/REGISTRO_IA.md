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
