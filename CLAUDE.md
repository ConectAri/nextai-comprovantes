# CLAUDE.md — Case Next AI (Grupo OLX | Banca de Gestores)

Este arquivo orienta o Claude Code neste repositório. Leia-o inteiro no início de cada sessão.
O repositório é **público**: nada sensível pode entrar nele.

## 1. Objetivo

Construir um agente que, para cada pedido de comprovante de pagamento, decide uma de três ações:

- `enviar`: identifica o comprovante correto e redige uma resposta curta.
- `pedir_informacao`: pede dados complementares.
- `escalar`: encaminha ao time financeiro (comprovante não encontrado ou solicitante sem permissão).

Os pedidos chegam em texto livre por CSV, Slack (JSON) e e-mail (.eml), muitas vezes sem data ou valor.

**Prioridades, nesta ordem:** (1) zero envio indevido; (2) acertos por tipo de ação; (3) qualidade de engenharia; (4) clareza para a banca.

**Erro mais grave:** enviar comprovante a quem não tem permissão. Na dúvida, perguntar ou escalar. Nunca enviar.

## 2. Dados (100% fictícios, mas tratados como sensíveis)

Ficam **somente na máquina local**, em `data/raw/`. Nunca vão para o Git.

- Comprovantes: 150.000 registros em 175 arquivos (100 XML, 50 TXT, 25 Excel), com defeitos de qualidade.
- Pedidos: 8.000 (3.000 CSV, 3.000 Slack JSON, 2.000 .eml).
- Cadastros (Excel): centros de custo com áreas donas, fornecedores e solicitantes.
- Política de atendimento e dicionário de layouts (Markdown).
- Gabarito de treino: 200 pedidos. Os outros 7.800 não têm gabarito e são a base da avaliação.

Regras de uso:

- Nunca assuma que os arquivos seguem o dicionário de layouts. Faça perfilamento antes de parsear.
- Use o gabarito de 200 **apenas para medir**, nunca para "ajustar à resposta" de pedidos específicos.
- Nunca imprima a base inteira no terminal. Use amostras (`head`, `LIMIT`) e agregações (DuckDB/pandas).

### Observações da inspeção inicial

- Gabarito de treino (200): 100 `enviar`, 50 `escalar`, 50 `pedir_informacao`; colunas `id_pedido, acao, protocolo, arquivo, motivo`.
- Pedidos trazem datas relativas ("ontem"), datas sem ano ("16/10"), valores aproximados ("uns R$ 15,4 mil") e nomes de fornecedor com erro de grafia. O gabarito indica envio nesses casos quando o pagamento é identificável.
- Os nomes dos arquivos não dizem o que há dentro deles. Slack: `messages[]` com `pedido_id`, `user_name`, `text`. E-mail: `From`, `Subject`, corpo e assinatura (nome e área).

## 3. Política de atendimento (6 regras)

1. **Folha:** comprovantes da folha (centro de custo `CC-RH-02`) só vão para solicitantes de RH ou Finanças. Outra área → `escalar`.
2. **Área dona do centro de custo:** só envia para solicitantes da área dona (aba `centros_de_custo`). Outra área → `escalar`. Se o comprovante não traz centro de custo, usar o centro de custo padrão do fornecedor (aba `fornecedores`).
3. **Mais de um pagamento possível:** se o pedido puder corresponder a pagamentos **diferentes**, perguntar data ou valor antes de enviar. Registros com o **mesmo protocolo** (2ª via ou cópia) são **o mesmo pagamento**; entre vias, vale a mais recente (2ª via).
4. **Dados bancários:** na resposta, nunca mostrar a conta de destino completa (no máximo os 4 últimos dígitos). Omitir o código de barras de boleto.
5. **Sem comprovante:** nenhum registro corresponde → `escalar`. Não inventar nem aproximar um registro.
6. **Informação mínima:** se o pedido não identifica o pagamento (ex.: só o nome de um fornecedor com vários pagamentos), perguntar data ou valor.

**Formato da resposta ao solicitante:** até 5 linhas, em português, cordial e objetivo. Se enviar, citar fornecedor, data e valor. Se perguntar, dizer exatamente o que falta. Se escalar, avisar que o financeiro vai retornar.

**Segurança adicional (D-029):** no pagamento único, se o centro de custo escrito for diferente do centro padrão do fornecedor → `escalar` (regra 2). Todo pagamento do fornecedor cujo padrão é `CC-RH-02` conta como folha.

As regras devem estar **em código**, de forma determinística, com um teste por regra.

### Ordem de decisão (ponto de partida; validar no gabarito)

1. Informação mínima insuficiente → `pedir_informacao`.
2. Buscar o comprovante. Nenhum resultado → `escalar`.
3. Dois ou mais candidatos → `pedir_informacao`.
4. Um candidato → checar permissão (regras 1 e 2). Sem permissão → `escalar`.
5. Com permissão → `enviar`, com dados bancários mascarados.

> A ordem de precedência final deve ser decidida com os dados do gabarito (por exemplo, quando falta informação e o solicitante também não tem permissão). **Quando decidir, registre a ordem definitiva aqui, com a justificativa.**

**Ordem definitiva (D-005, tarefa 3.3):** solicitante fora do cadastro → escalar; Finanças fora da folha → escalar; depois os passos 1 a 5 acima, em que vários candidatos sem nenhuma permissão escalam. A ordem alternativa (permissão antes da informação mínima) deu o mesmo resultado nos 200 do gabarito e nos 8.000 pedidos; fica a `base` porque só decide permissão sobre um pagamento identificado.

## 4. Segurança (regras duras)

- Nenhuma chave de API, token ou senha no código ou no histórico. Use `.env` (fora do Git) e mantenha um `.env.example` sem valores reais.
- **Não leia nem imprima o conteúdo de `.env`.**
- `.gitignore` deve conter, no mínimo: `data/`, `*.zip`, `.env`, `.venv/`, `.idea/`, `.vscode/`, `__pycache__/`, `.pytest_cache/`.
- Nenhum dado pessoal, nenhum arquivo da base e nenhum dado bancário completo em código, testes, logs, documentação ou `predicoes.csv`.
- Testes devem usar **dados sintéticos pequenos** criados no próprio teste, nunca trechos copiados da base.
- Antes de qualquer commit: rodar `git status`, conferir os arquivos e adicionar por nome. **Não use `git add .` ou `git add -A` sem conferir.**
- Se um segredo ou dado da base for commitado por engano, avise imediatamente. Não tente "esconder" com um commit posterior; o histórico precisa ser limpo.

## 5. Arquitetura preferida

Pipeline determinístico, com LLM apenas como apoio para extrair dados de texto livre difícil:

1. Parsers (XML, TXT, Excel) → esquema único de comprovantes.
2. Leitura dos pedidos (CSV, Slack JSON, .eml) → esquema único de pedidos.
3. Extração de campos (solicitante, área, data, valor, fornecedor): regex e regras primeiro.
4. Busca do comprovante: chave exata primeiro; similaridade (rapidfuzz) só quando necessário, com limiar justificado e sem falsos positivos. Se o nome continua ambíguo, um segundo caminho (alternativa A, D-021) aceita só o único fornecedor do cadastro com pagamento de data **e** valor compatíveis, fora da folha, com flag e nota na justificativa; `alternativa_a=False` em `resolver_fornecedor` volta à regra de antes.
5. Motor de decisão com as 6 regras.
6. Resposta curta (com dados bancários mascarados) e gravação do `predicoes.csv`.

Qualquer uso de LLM precisa de justificativa (o que as regras não resolveram), medição do ganho e estimativa de custo. Sem chaves no código.

## 6. Estrutura do repositório

```
.
├── CLAUDE.md
├── README.md                # instalação, pasta da base, como rodar, decisões
├── predicoes.csv            # saída final (7.800 pedidos)
├── pyproject.toml / requirements.txt
├── .env.example
├── .gitignore
├── src/nextai/
│   ├── parsers/             # xml, txt, excel (comprovantes)
│   ├── pedidos/             # csv, slack, eml + extração de campos
│   ├── busca.py             # normalização e busca do comprovante
│   ├── politica.py          # as 6 regras
│   ├── decisao.py           # ordem de precedência
│   ├── mascaramento.py      # dados bancários
│   └── cli.py
├── tests/                   # pytest: 1 por regra e 1 por parser, no mínimo
├── docs/
│   ├── qualidade_dados.md
│   ├── DECISOES.md          # decisões e premissas (para a banca)
│   ├── REGISTRO_IA.md
│   ├── custos.md
│   └── avaliacao.md         # matriz de confusão e erros
└── data/                    # NÃO versionado (raw/, processed/)
```

`predicoes.csv` (decisões D-001 e D-002 em `docs/DECISOES.md`): contém **apenas os 7.800 pedidos sem gabarito** (excluir os 200 do treino), mas o agente roda nos 8.000 para poder medir nos 200. Colunas, nesta ordem: `id_pedido`, `acao` (`enviar`, `pedir_informacao` ou `escalar`), `protocolo`, `arquivo`, `justificativa`, `resposta_rascunho`. O site do case grafa algumas com inicial maiúscula, mas diz seguir o padrão do CSV de treino (minúsculas): usar minúsculas e manter os nomes em **uma constante única** no código, para trocar a grafia em uma linha.

## 7. Convenções de código

- Python 3.11+, modular, com type hints.
- `ruff` para estilo e lint; `pytest` para testes.
- Funções pequenas e puras sempre que possível; as regras da política não dependem de I/O.
- Commits pequenos, com mensagem descritiva no imperativo (ex.: `Adiciona parser de XML de comprovantes`).
- Sem código morto, sem `print` de dados da base, sem caminhos absolutos da minha máquina. O caminho da base é configurável (padrão `data/raw/`).

Comandos (preencher conforme o projeto evoluir):

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ruff check .
pytest -q
export PYTHONPATH=src    # pipeline completo, nesta ordem; gera predicoes.csv
python -m nextai.parsers && python -m nextai.pedidos && python -m nextai.busca
python -m nextai.decisao && python -m nextai.predicoes
```

## 8. Qualidade de dados

Para cada defeito encontrado, registre em `docs/qualidade_dados.md`: o que é, quantos casos, um exemplo (mascarado) e como foi tratado. Hipóteses a verificar (não assumir): codificação de texto, formatos mistos de data, vírgula/ponto em valores, campos vazios, duplicatas, IDs inconsistentes, centros de custo inexistentes.

## 9. Avaliação

- Reportar matriz de confusão e acerto por ação no gabarito de 200.
- Destacar **separadamente** os erros graves (envio sem permissão).
- **Nunca inventar** métricas, volumes ou horas economizadas. Use só o que foi medido, com premissas explícitas.

## 10. Como trabalhar comigo

- Eu preciso **explicar e defender cada decisão** em uma banca. Depois de cada tarefa, entregue: (a) o que mudou, em linguagem simples; (b) por que foi feito assim, em 2 ou 3 linhas; (c) como eu verifico; (d) riscos ou limites da sua solução.
- Tarefas pequenas e focadas. Se uma tarefa for grande ou cara em uso do plano, avise e proponha dividir. O limite de uso é compartilhado com o chat.
- Não há canal para tirar dúvidas com o programa. Se faltar informação, faça no máximo 2 perguntas objetivas a mim. Se for ambíguo, declare a suposição, siga e **registre como nova decisão em `docs/DECISOES.md`** (contexto, opções, escolha, justificativa, como reverter).
- Não instale dependências novas sem me avisar o motivo.
- Se algo ameaçar o prazo, avise e proponha corte de escopo.
- Ao fim de cada sessão, gere uma entrada para `docs/REGISTRO_IA.md` no formato: data, ferramenta (Claude Code), prompt resumido, o que foi aceito, o que foi rejeitado ou revisado manualmente e por quê.

## 11. Prazos

- Hoje (início do trabalho): 13/12/2026. Repositório enviado até 16/12/2026 às 12h (limite pessoal 13h).
- A regra do case é: até 14h do dia anterior à banca; commits posteriores são desconsiderados.

## 12. Definição de pronto

Repositório rodando do zero seguindo o README, `predicoes.csv` gerado, testes passando, relatório de qualidade de dados e registro de IA completos, nada sensível commitado.
