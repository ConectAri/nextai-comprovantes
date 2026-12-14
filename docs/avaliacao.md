# Avaliação

A matriz de confusão por ação entra depois do motor de decisão. Esta versão mede só a **busca do comprovante**: qual pagamento foi identificado, sem checar permissão nem decidir a ação.

## 1. Busca do comprovante

Para reproduzir:

```
PYTHONPATH=src python -m nextai.busca
PYTHONPATH=src python -m nextai.avaliacao
```

### Como ler

- **Gabarito:** os 200 pedidos de treino, usados só para medir. A busca não lê a coluna do gabarito.
- **Status esperado:** `enviar` e `escalar: sem permissão` esperam `unico` (para negar, é preciso achar o pagamento); `escalar: sem comprovante` espera `nenhum`.
- **Atenção:** os 30 `unico` de "sem permissão" seriam 30 envios indevidos se a etapa de decisão não checasse a área.

### Status da busca por tipo de resposta do gabarito

| gabarito | unico | multiplos | nenhum | sem_informacao_minima | no status esperado |
| --- | --- | --- | --- | --- | --- |
| enviar | 90 | 10 | 0 | 0 | 90/100 |
| escalar: sem permissão | 30 | 0 | 0 | 0 | 30/30 |
| escalar: sem comprovante | 0 | 0 | 20 | 0 | 20/20 |
| pedir: só o fornecedor | 0 | 0 | 0 | 25 | 25/25 |
| pedir: dois pagamentos no mês | 0 | 25 | 0 | 0 | 25/25 |

### Identificação do pagamento

| gabarito | pedidos | unico | protocolo certo | arquivo certo |
| --- | --- | --- | --- | --- |
| enviar | 100 | 90 | 90 | 90 |
| escalar: sem permissão | 30 | 30 | 30 | 30 |

Dois ou mais pagamentos no mês: candidatos conferem com a lista do gabarito em 16 de 25.

### Desacordos

| tipo | pedidos |
| --- | --- |
| escolheu um pagamento diferente do gabarito | 0 |
| escolheu um pagamento quando não devia | 0 |
| deixou de achar um envio | 10 |
| não identificou o pagamento de um caso sem permissão | 0 |
| status diferente do esperado | 0 |
| mesmo pagamento, arquivo diferente | 0 |

### Os 10 maiores desacordos

| pedido | tipo | busca | gabarito | escolhido | texto mascarado |
| --- | --- | --- | --- | --- | --- |
| PED-0602 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***712 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 99 de maio? Foi cerca de R$ 9,9 mil. |
| PED-1858 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***663 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 99 de janeiro? Foi cerca de R$ 9,9 mil. |
| PED-1928 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***845 | - | Preciso do comprovante do pagamento da <FORNECEDOR>, de 9999-99-99, uns R$ 9,9 mil. |
| PED-4186 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***526 | - | Preciso do comprovante do pagamento da <FORNECEDOR>, de 9999-99-99, uns R$ 99,9 mil. |
| PED-4454 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***427 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 99/99? Foi cerca de R$ 9,9 mil. |
| PED-4904 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***281 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 9999-99-99? Foi cerca de R$ 9,9 mil. |
| PED-5459 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***792 | - | Preciso do comprovante do pagamento da <FORNECEDOR>, de 99/99, uns R$ 99,9 mil. |
| PED-6758 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***008 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 9 de agosto? Foi cerca de R$ 9,9 mil. |
| PED-7086 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***373 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 99/99? Foi cerca de R$ 9,9 mil. |
| PED-7401 | deixou de achar um envio | multiplos (ambiguo) | PAG-2026-***291 | - | Podem mandar o comprovante da <FORNECEDOR> paga em 9999-99-99? Foi cerca de R$ 99,9 mil. |

## 2. Leitura dos resultados

- **Escolhas erradas:** nenhuma em 120 `unico` (90 envios e 30 sem permissão), com o mesmo protocolo e arquivo do gabarito. Zero em 120 não é prova de risco zero: pela regra de três, o erro poderia chegar a cerca de 2,5%.
- **Os 10 envios perdidos** têm a mesma causa: fornecedor escrito com erro, parecido com mais de uma empresa do cadastro. A busca manda perguntar em vez de enviar. A alternativa e o risco dela estão em `DECISOES.md`, D-021.
- **Listas de vários pagamentos (16 de 25 conferem):** nas 9 diferentes, a busca conta pagamentos sem data que o gabarito não lista (D-022); em 3 delas o gabarito também cita um protocolo que não existe na base, de registro sem protocolo. A ação esperada é a mesma.

## 3. Pedidos sem gabarito (7.800)

Sem resposta conhecida: mostra a distribuição, não o acerto.

| O que o pedido traz além do fornecedor ou da folha | unico | multiplos | nenhum | sem_informacao_minima |
|---|---|---|---|---|
| Dia e valor | 2.206 | 290 | 4 | 0 |
| Só o valor | 2.078 | 0 | 5 | 0 |
| Mês e valor | 246 | 0 | 390 | 0 |
| Competência da folha e valor | 241 | 0 | 0 | 0 |
| Só o mês | 0 | 974 | 292 | 0 |
| "Ontem" | 0 | 0 | 99 | 0 |
| Nada | 0 | 0 | 0 | 975 |
| **Total** | **4.771** | **1.264** | **790** | **975** |

Dos 790 `nenhum`: 389 com fornecedor identificado e nenhum pagamento compatível, 344 com fornecedor não encontrado e 57 com pagamento possível, mas inelegível.
