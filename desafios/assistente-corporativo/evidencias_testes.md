# Evidências de Testes - Assistente Corporativo

- **Data da execução:** `2026-12-24 14:53:20`
- **Modelo LLM:** `gemini-3.5-flash-lite` (temperatura `0.0`)
- **Modelo de embedding:** `gemini-embedding-001`
- **Banco vetorial:** ChromaDB (`politica_viagens_corporativas`)
- **Top-K:** `5` | **Reranking:** `ligado` (Top-N: `3`)

## Resumo

- Total de perguntas testadas: **9**
- Chunks esperados encontrados na busca Top-K: **9/9**
- Chunks esperados mantidos após reranking/filtro: **9/9**

| # | Tipo | Esperado | Recuperados (Top-K) | Selecionados | Status |
|---:|---|---|---|---|---|
| 1 | Pergunta direta | 006 | 006, 005, 008, 007, 015 | 006, 008 | OK |
| 2 | Combinação de informações | 010 | 010, 011, 013, 015, 014 | 010, 015, 013 | OK |
| 3 | Múltiplos chunks | 005, 006 | 006, 005, 001, 007, 003 | 006, 005 | OK |
| 4 | Interpretação de regras | 004 | 004, 003, 002, 001, 006 | 004 | OK |
| 5 | Combinação de informações e cálculo | 012 | 012, 013, 006, 003, 002 | 012 | OK |
| 6 | Informações relacionadas | 013 | 013, 015, 011, 012, 010 | 013, 010, 015 | OK |
| 7 | Fora da base documental | Nenhum (fora da base) | 001, 007, 003, 002, 012 | Nenhum | OK |
| 8 | Identificação de exceção | 014 | 014, 002, 012, 003, 001 | 014, 002, 003 | OK |
| 9 | Prazos de processamento | 011 | 011, 010, 015, 013, 002 | 011 | OK |

## Detalhes por pergunta

### Pergunta 1 - Pergunta direta

**Pergunta:** Qual é o limite diário de reembolso para despesas com alimentação?

**Chunks esperados:** 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.8303 | 10.0/10 | Responde diretamente à pergunta informando o limite diário de reembolso para alimentação. |
| 2 | `005` | Hospedagem | 0.7211 | 0.0/10 | Trata de hospedagem, não de alimentação. |
| 3 | `008` | Despesas nao reembolsaveis | 0.6997 | 3.0/10 | Menciona despesas não reembolsáveis em geral, mas não especifica o limite diário para alimentação. |
| 4 | `007` | Transporte terrestre | 0.6864 | 0.0/10 | Trata de transporte terrestre e não de alimentação. |
| 5 | `015` | Responsabilidades do colaborador | 0.6724 | 2.0/10 | Aborda responsabilidades gerais do colaborador, sem citar valores para alimentação. |

**Chunks enviados ao LLM:** 006, 008

**Resposta gerada:**

> O limite diário de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar.
> 
> Fontes: Chunk 006

**Referência esperada (enunciado):**

O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Bebidas alcoólicas não são reembolsáveis.

---

### Pergunta 2 - Combinação de informações

**Pergunta:** Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?

**Chunks esperados:** 010

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `010` | Prazo para prestacao de contas | 0.8235 | 10.0/10 | Responde diretamente à pergunta informando o prazo exato de 5 dias úteis após o retorno. |
| 2 | `011` | Analise e pagamento dos reembolsos | 0.7429 | 3.0/10 | Trata do prazo para análise financeira, mas não do prazo para o colaborador apresentar as contas. |
| 3 | `013` | Devolucao de valores nao utilizados | 0.7263 | 4.0/10 | Trata da devolução de valores não utilizados, que possui o mesmo prazo, mas não é especificamente sobre a prestação de contas. |
| 4 | `015` | Responsabilidades do colaborador | 0.7175 | 6.0/10 | Menciona a responsabilidade de apresentar a prestação dentro do prazo, mas não especifica quantos dias são. |
| 5 | `014` | Viagens emergenciais | 0.7124 | 3.0/10 | Aborda viagens emergenciais e antecipação, com menção genérica às regras de prestação de contas sem detalhar o prazo. |

**Chunks enviados ao LLM:** 010, 015, 013

**Resposta gerada:**

> Com base na política de viagens, você deverá apresentar a prestação de contas em até 5 dias úteis após o retorno da viagem. 
> 
> Fazendo a contagem a partir de uma viagem que termina na segunda-feira (considerando os dias úteis seguintes):
> - 1º dia útil: Terça-feira
> - 2º dia útil: Quarta-feira
> - 3º dia útil: Quinta-feira
> - 4º dia útil: Sexta-feira
> - 5º dia útil: Segunda-feira da semana seguinte (ressalvando que feriados nacionais ou locais no meio desse período não contam como dias úteis).
> 
> Portanto, o prazo limite é o 5º dia útil após o retorno.
> 
> Fontes: Chunk 010

**Referência esperada (enunciado):**

A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno. Retornando na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte.

---

### Pergunta 3 - Múltiplos chunks

**Pergunta:** Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?

**Chunks esperados:** 005, 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.7703 | 10.0/10 | Responde diretamente à parte da pergunta sobre os limites financeiros para alimentação. |
| 2 | `005` | Hospedagem | 0.7591 | 10.0/10 | Responde diretamente à parte da pergunta sobre os limites financeiros para hospedagem. |
| 3 | `001` | Objetivo e abrangencia | 0.7113 | 0.0/10 | Não trata do assunto de limites financeiros para hospedagem ou alimentação. |
| 4 | `007` | Transporte terrestre | 0.7068 | 0.0/10 | Trata de transporte terrestre, não de hospedagem ou alimentação. |
| 5 | `003` | Aprovacao de viagens | 0.6890 | 2.0/10 | Trata de aprovação geral de viagens e limites para o custo total, sem detalhar hospedagem ou alimentação. |

**Chunks enviados ao LLM:** 006, 005

**Resposta gerada:**

> Com base na política de viagens corporativas, os limites financeiros são:
> 
> * **Alimentação:** O limite para reembolso é de até R$ 120,00 por dia de viagem (contemplando café da manhã, almoço e jantar).
> * **Hospedagem:** O limite de reembolso é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas acima desse valor precisam de prévia autorização da diretoria responsável.
> 
> Fontes: Chunk 005, Chunk 006

**Referência esperada (enunciado):**

Hospedagem: R$ 350,00 por diária (incluindo taxas obrigatórias; acima disso exige autorização prévia da diretoria). Alimentação: R$ 120,00 por dia de viagem (café da manhã, almoço e jantar; sem bebidas alcoólicas).

---

### Pergunta 4 - Interpretação de regras

**Pergunta:** Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?

**Chunks esperados:** 004

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `004` | Passagens aereas | 0.7224 | 10.0/10 | Responde diretamente à pergunta sobre a compra de passagens em classe executiva e as exceções permitidas. |
| 2 | `003` | Aprovacao de viagens | 0.6221 | 2.0/10 | Trata de aprovação de viagens e alçada de valores, sem mencionar classe executiva ou voos longos. |
| 3 | `002` | Solicitacao de viagens | 0.6056 | 0.0/10 | Fala sobre o prazo de antecedência para solicitação de viagens, não abordando passagens aéreas ou classe executiva. |
| 4 | `001` | Objetivo e abrangencia | 0.6015 | 0.0/10 | Descreve apenas o objetivo e a abrangência geral da política de viagens. |
| 5 | `006` | Alimentacao | 0.5985 | 0.0/10 | Trata exclusivamente de despesas com alimentação, sendo irrelevante para a pergunta sobre passagens aéreas. |

**Chunks enviados ao LLM:** 004

**Resposta gerada:**

> Não, a aquisição de passagens em classe executiva não é permitida, salvo em caso de autorização excepcional e formal da diretoria. O texto estabelece que as passagens devem ser adquiridas preferencialmente na classe econômica, considerando o menor custo total.
> 
> Fontes: Chunk 004

**Referência esperada (enunciado):**

As passagens devem ser compradas preferencialmente na classe econômica. Classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. A duração do voo, sozinha, não libera a compra.

---

### Pergunta 5 - Combinação de informações e cálculo

**Pergunta:** Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?

**Chunks esperados:** 012

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `012` | Adiantamento de despesas | 0.7845 | 10.0/10 | Responde diretamente à pergunta informando que o limite do adiantamento é de 70% da estimativa total. |
| 2 | `013` | Devolucao de valores nao utilizados | 0.7201 | 2.0/10 | Trata da devolução de valores não utilizados, sem relação com o cálculo do valor máximo do adiantamento. |
| 3 | `006` | Alimentacao | 0.6942 | 0.0/10 | Trata de regras de reembolso de alimentação, não abordando o assunto de adiantamento. |
| 4 | `003` | Aprovacao de viagens | 0.6927 | 0.0/10 | Trata da aprovação de viagens e limites de alçada para a diretoria, irrelevante para o cálculo do adiantamento. |
| 5 | `002` | Solicitacao de viagens | 0.6896 | 0.0/10 | Trata dos prazos e requisitos gerais para solicitação de viagens, sem citar regras de adiantamento. |

**Chunks enviados ao LLM:** 012

**Resposta gerada:**

> O valor máximo que você pode solicitar como adiantamento é de 70% da estimativa total das despesas autorizadas. 
> 
> Fazendo o cálculo com base no seu caso:
> R$ 4.000,00 x 70% = **R$ 2.800,00**
> 
> Fontes: Chunk 012

**Referência esperada (enunciado):**

O adiantamento não pode ultrapassar 70% da estimativa total das despesas autorizadas: R$ 4.000,00 × 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato.

---

### Pergunta 6 - Informações relacionadas

**Pergunta:** Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?

**Chunks esperados:** 013

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `013` | Devolucao de valores nao utilizados | 0.7495 | 10.0/10 | Responde diretamente à pergunta, explicando o procedimento e o prazo de 5 dias úteis para a devolução da diferença do adiantamento. |
| 2 | `015` | Responsabilidades do colaborador | 0.6762 | 4.0/10 | Menciona a necessidade de devolução de valores indevidos de forma genérica, mas não detalha o processo específico para a sobra de adiantamento. |
| 3 | `011` | Analise e pagamento dos reembolsos | 0.6622 | 1.0/10 | Trata de reembolso de despesas e prazos para análise pelo setor financeiro, sem relação com a devolução de adiantamentos não utilizados. |
| 4 | `012` | Adiantamento de despesas | 0.6608 | 3.0/10 | Fala sobre as regras gerais para solicitar adiantamento, mas não sobre o que fazer com a sobra após a viagem. |
| 5 | `010` | Prazo para prestacao de contas | 0.6449 | 6.0/10 | Complementa a resposta ao informar o prazo para a prestação de contas que deve acompanhar a devolução dos valores. |

**Chunks enviados ao LLM:** 013, 010, 015

**Resposta gerada:**

> Com base na política de viagens, como o valor adiantado foi superior às despesas efetivamente realizadas, você deverá devolver a diferença à empresa no prazo de 5 dias úteis após o retorno da viagem. 
> 
> Para calcular a diferença a devolver:
> * Valor adiantado: R$ 3.000,00
> * Despesas realizadas: R$ 2.400,00
> * **Diferença a devolver: R$ 600,00**
> 
> A devolução deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro. Além disso, você também deve apresentar a prestação de contas (contendo os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria) em até 5 dias úteis após o retorno da viagem.
> 
> Fontes: Chunk 013, Chunk 010

**Referência esperada (enunciado):**

Devolver à empresa a diferença de R$ 600,00 em até 5 dias úteis após o retorno da viagem, por transferência para a conta indicada pelo setor financeiro.

---

### Pergunta 7 - Fora da base documental

**Pergunta:** A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?

**Chunks esperados:** Nenhum (fora da base)

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `001` | Objetivo e abrangencia | 0.7499 | 0.0/10 | Não avaliado pelo reranker. |
| 2 | `007` | Transporte terrestre | 0.7362 | 0.0/10 | Não avaliado pelo reranker. |
| 3 | `003` | Aprovacao de viagens | 0.7023 | 0.0/10 | Não avaliado pelo reranker. |
| 4 | `002` | Solicitacao de viagens | 0.6925 | 0.0/10 | Não avaliado pelo reranker. |
| 5 | `012` | Adiantamento de despesas | 0.6721 | 0.0/10 | Não avaliado pelo reranker. |

**Chunks enviados ao LLM:** Nenhum

**Resposta gerada:**

> A documentação disponibilizada sobre a Política de Viagens Corporativas não contém informações suficientes para responder a esta pergunta.

**Referência esperada (enunciado):**

A documentação disponibilizada não informa se é permitido levar acompanhantes. O assistente não deve inventar uma regra nem usar conhecimento externo.

---

### Pergunta 8 - Identificação de exceção

**Pergunta:** Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?

**Chunks esperados:** 014

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `014` | Viagens emergenciais | 0.8052 | 10.0/10 | Responde diretamente à pergunta, confirmando que a antecedência pode ser dispensada em emergências, desde que justificada e aprovada pelo gestor. |
| 2 | `002` | Solicitacao de viagens | 0.7628 | 6.0/10 | Traz o contexto da regra geral de 7 dias de antecedência, complementando a resposta sobre a exceção. |
| 3 | `012` | Adiantamento de despesas | 0.7049 | 2.0/10 | Trata de adiantamento de despesas, sem relação com o prazo de antecedência da viagem. |
| 4 | `003` | Aprovacao de viagens | 0.6760 | 3.0/10 | Trata de aprovação de gestores e diretoria, mas não aborda especificamente o prazo de antecedência para viagens emergenciais. |
| 5 | `001` | Objetivo e abrangencia | 0.6693 | 1.0/10 | Apenas apresenta o objetivo geral da política de viagens, sem utilidade para a pergunta específica. |

**Chunks enviados ao LLM:** 014, 002, 003

**Resposta gerada:**

> Sim, você pode solicitar a viagem sem cumprir a antecedência mínima de 7 dias. Em situações excepcionais que exijam deslocamento imediato (viagens emergenciais), a antecedência mínima pode ser dispensada. 
> 
> No entanto, para que isso ocorra, a viagem emergencial deverá ser justificada formalmente e aprovada pelo seu gestor imediato. Ressalta-se que as demais regras de prestação de contas e comprovação de despesas continuam aplicáveis.
> 
> Fontes: Chunk 014, Chunk 002

**Referência esperada (enunciado):**

Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias pode ser dispensada, desde que haja justificativa formal e aprovação do gestor imediato. As demais regras de prestação de contas e comprovação continuam valendo.

---

### Pergunta 9 - Prazos de processamento

**Pergunta:** Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?

**Chunks esperados:** 011

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `011` | Analise e pagamento dos reembolsos | 0.8077 | 10.0/10 | Responde diretamente à pergunta informando os prazos exatos para análise (10 dias úteis) e pagamento (5 dias úteis). |
| 2 | `010` | Prazo para prestacao de contas | 0.7279 | 2.0/10 | Trata do prazo para o colaborador apresentar a prestação de contas, mas não do prazo da empresa para analisar e pagar. |
| 3 | `015` | Responsabilidades do colaborador | 0.6818 | 0.0/10 | Fala sobre as responsabilidades gerais do colaborador, sem relação com os prazos de análise e pagamento. |
| 4 | `013` | Devolucao de valores nao utilizados | 0.6628 | 0.0/10 | Trata da devolução de valores adiantados não utilizados, não abordando a análise e o pagamento de reembolsos. |
| 5 | `002` | Solicitacao de viagens | 0.6431 | 0.0/10 | Trata da antecedência para solicitação de viagens, sem relação com prestação de contas. |

**Chunks enviados ao LLM:** 011

**Resposta gerada:**

> Com base na política de viagens, os prazos são os seguintes:
> 
> 1. **Análise das despesas:** O setor financeiro tem até **10 dias úteis**, contados a partir do recebimento da prestação de contas completa, para analisar as despesas.
> 2. **Pagamento:** Após a aprovação, o pagamento será realizado em até **5 dias úteis**, por meio de depósito na conta bancária cadastrada pelo colaborador.
> 
> Fontes: Chunk 011

**Referência esperada (enunciado):**

O setor financeiro tem até 10 dias úteis após o recebimento da prestação completa para analisar e até 5 dias úteis após a aprovação para pagar (máximo de até 15 dias úteis).

---
