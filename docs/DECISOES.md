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
- **Validação:** medir nos 200 do gabarito; o limiar de similaridade será justificado pelos dados, sem ajustar caso a caso.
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
