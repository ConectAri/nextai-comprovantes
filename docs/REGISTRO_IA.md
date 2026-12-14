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
