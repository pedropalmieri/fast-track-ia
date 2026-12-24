# Evidências de Testes - Assistente Corporativo

- **Data da execução:** `2026-12-24 15:13:46`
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
| 1 | Pergunta direta | 006 | 006, 005, 008, 007, 015 | 006, 008, 015 | OK |
| 2 | Combinação de informações | 010 | 010, 011, 013, 015, 014 | 010, 015, 013 | OK |
| 3 | Múltiplos chunks | 005, 006 | 006, 005, 001, 007, 003 | 006, 005, 003 | OK |
| 4 | Interpretação de regras | 004 | 004, 003, 002, 001, 006 | 004 | OK |
| 5 | Combinação de informações e cálculo | 012 | 012, 013, 006, 003, 002 | 012, 013 | OK |
| 6 | Informações relacionadas | 013 | 013, 015, 011, 012, 010 | 013, 015, 010 | OK |
| 7 | Fora da base documental | Nenhum (fora da base) | 001, 007, 003, 002, 012 | Nenhum | OK |
| 8 | Identificação de exceção | 014 | 014, 002, 012, 003, 001 | 014, 002, 003 | OK |
| 9 | Prazos de processamento | 011 | 011, 010, 015, 013, 002 | 011 | OK |

## Detalhes por pergunta

### Pergunta 1 - Pergunta direta

**Pergunta:** Qual é o limite diário de reembolso para despesas com alimentação?

**Chunks esperados:** 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.8303 | 10.0/10 | Responde diretamente à pergunta informando o limite diário de reembolso para alimentação e o que ele contempla. |
| 2 | `005` | Hospedagem | 0.7211 | 0.0/10 | Trata de hospedagem, não de alimentação. |
| 3 | `008` | Despesas nao reembolsaveis | 0.6997 | 4.0/10 | Menciona bebidas alcoólicas não reembolsáveis, o que tangencia o tema, mas não traz o limite diário. |
| 4 | `007` | Transporte terrestre | 0.6864 | 0.0/10 | Trata de transporte terrestre, não de alimentação. |
| 5 | `015` | Responsabilidades do colaborador | 0.6724 | 3.0/10 | Fala sobre responsabilidades gerais do colaborador e respeito aos limites, mas não cita valores de alimentação. |

**Chunks enviados ao LLM:** 006, 008, 015

**Resposta gerada:**

> O limite diário de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. Ressalta-se que despesas com bebidas alcoólicas não são reembolsáveis.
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
| 1 | `010` | Prazo para prestacao de contas | 0.8235 | 10.0/10 | Responde diretamente à pergunta informando o prazo exato de 5 dias úteis após o retorno da viagem. |
| 2 | `011` | Analise e pagamento dos reembolsos | 0.7429 | 3.0/10 | Trata do prazo do setor financeiro para análise e reembolso, não do prazo do colaborador para prestar contas. |
| 3 | `013` | Devolucao de valores nao utilizados | 0.7263 | 4.0/10 | Trata do prazo de devolução de valores não utilizados e não diretamente do prazo de prestação de contas. |
| 4 | `015` | Responsabilidades do colaborador | 0.7175 | 6.0/10 | Menciona a responsabilidade de apresentar a prestação dentro do prazo, mas sem citar o número de dias. |
| 5 | `014` | Viagens emergenciais | 0.7124 | 2.0/10 | Trata de viagens emergenciais e antecedência, sem foco na prestação de contas após o retorno. |

**Chunks enviados ao LLM:** 010, 015, 013

**Resposta gerada:**

> Com base na política de viagens corporativas, a prestação de contas deve ser apresentada em até 5 dias úteis após o retorno da viagem. 
> 
> Considerando que você retornou na segunda-feira, a contagem dos 5 dias úteis deve ser feita da seguinte forma, desconsiderando finais de semana e feriados (caso haja):
> 
> * **1º dia útil:** Terça-feira
> * **2º dia útil:** Quarta-feira
> * **3º dia útil:** Quinta-feira
> * **4º dia útil:** Sexta-feira
> * **5º dia útil:** Segunda-feira da semana seguinte
> 
> Portanto, você deverá apresentar a prestação de contas até o 5º dia útil após o seu retorno.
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
| 1 | `006` | Alimentacao | 0.7703 | 10.0/10 | Responde diretamente à parte da pergunta sobre o limite financeiro para alimentação. |
| 2 | `005` | Hospedagem | 0.7591 | 10.0/10 | Responde diretamente à parte da pergunta sobre o limite financeiro para hospedagem. |
| 3 | `001` | Objetivo e abrangencia | 0.7113 | 0.0/10 | O trecho trata apenas do objetivo e abrangência da política, sem citar limites de gastos. |
| 4 | `007` | Transporte terrestre | 0.7068 | 1.0/10 | Trata de transporte terrestre, assunto diferente de hospedagem e alimentação. |
| 5 | `003` | Aprovacao de viagens | 0.6890 | 3.0/10 | Trata de aprovação geral de viagens e valores de alçada, mas não especifica limites para hospedagem e alimentação. |

**Chunks enviados ao LLM:** 006, 005, 003

**Resposta gerada:**

> Com base na política de viagens corporativas, os limites financeiros são os seguintes:
> 
> * **Alimentação:** O limite de reembolso é de **R$ 120,00 por dia de viagem**. Esse limite contempla café da manhã, almoço e jantar. É importante destacar que as despesas com bebidas alcoólicas não são reembolsáveis.
> * **Hospedagem:** O limite de reembolso é de **R$ 350,00 por diária**, incluindo taxas obrigatórias. A hospedagem deve ser realizada preferencialmente em hotéis conveniados à empresa. Caso haja despesas superiores a esse limite, elas deverão ser previamente autorizadas pela diretoria responsável.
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
| 1 | `004` | Passagens aereas | 0.7224 | 10.0/10 | Responde diretamente à pergunta sobre a classe executiva, informando que a classe econômica é a regra e que executiva só é permitida com autorização da diretoria. |
| 2 | `003` | Aprovacao de viagens | 0.6221 | 2.0/10 | Trata de aprovação geral de viagens e alçadas de valor, mas não menciona classe executiva ou voos longos. |
| 3 | `002` | Solicitacao de viagens | 0.6056 | 0.0/10 | Trata do prazo de solicitação de viagens, sem relação com classes de passagens aéreas. |
| 4 | `001` | Objetivo e abrangencia | 0.6015 | 0.0/10 | Apresenta o objetivo geral da política de viagens, sem tratar de passagens aéreas. |
| 5 | `006` | Alimentacao | 0.5985 | 0.0/10 | Trata de regras de reembolso de alimentação, sem relação com a pergunta. |

**Chunks enviados ao LLM:** 004

**Resposta gerada:**

> Não, a aquisição de passagens em classe executiva não é permitida, salvo em caso de autorização excepcional e formal da diretoria (o fato de o voo ser muito longo não libera a exceção por si só, sendo obrigatória a autorização da diretoria). As passagens devem ser adquiridas preferencialmente na classe econômica, considerando o menor custo total, os horários e as necessidades operacionais da viagem.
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
| 1 | `012` | Adiantamento de despesas | 0.7845 | 10.0/10 | Responde diretamente à pergunta informando o limite percentual (70%) para o cálculo do valor máximo de adiantamento com base na estimativa. |
| 2 | `013` | Devolucao de valores nao utilizados | 0.7201 | 3.0/10 | Trata da devolução de valores após a viagem, tendo pouca relação com o cálculo do valor máximo de adiantamento. |
| 3 | `006` | Alimentacao | 0.6942 | 0.0/10 | Trata de reembolso de alimentação, não tendo relação com adiantamento de despesas. |
| 4 | `003` | Aprovacao de viagens | 0.6927 | 0.0/10 | Trata de regras de aprovação de viagens por alçada de valor, sem mencionar adiantamento. |
| 5 | `002` | Solicitacao de viagens | 0.6896 | 2.0/10 | Menciona a estimativa de despesas no contexto de solicitação de viagem, mas não explica o cálculo do adiantamento. |

**Chunks enviados ao LLM:** 012, 013

**Resposta gerada:**

> Com base na política de viagens, o valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas. 
> 
> Passo a passo do cálculo:
> 1. Estimativa total das despesas autorizadas: R$ 4.000,00
> 2. Percentual máximo permitido para o adiantamento: 70%
> 3. Cálculo do valor máximo: R$ 4.000,00 × 70% = R$ 2.800,00
> 
> Portanto, o valor máximo que você pode solicitar como adiantamento é de **R$ 2.800,00**, lembrando que a solicitação deve ser feita juntamente com o pedido de viagem e está sujeita à aprovação do gestor imediato.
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
| 1 | `013` | Devolucao de valores nao utilizados | 0.7495 | 10.0/10 | Responde diretamente à pergunta, explicando o procedimento e o prazo para a devolução do valor não utilizado. |
| 2 | `015` | Responsabilidades do colaborador | 0.6762 | 6.0/10 | Traz contexto complementar sobre a responsabilidade do colaborador com os recursos financeiros e a necessidade de devolução de valores indevidos. |
| 3 | `011` | Analise e pagamento dos reembolsos | 0.6622 | 2.0/10 | Trata do prazo de análise e pagamento de reembolsos, assunto distinto de devolução de adiantamento. |
| 4 | `012` | Adiantamento de despesas | 0.6608 | 3.0/10 | Explica como solicitar o adiantamento, mas não aborda o que fazer com a sobra do dinheiro. |
| 5 | `010` | Prazo para prestacao de contas | 0.6449 | 5.0/10 | Complementa a situação ao informar o prazo para apresentação da prestação de contas após a viagem. |

**Chunks enviados ao LLM:** 013, 015, 010

**Resposta gerada:**

> Com base no contexto fornecido, caso o valor adiantado seja superior às despesas efetivamente realizadas (como no seu caso, em que recebeu R$ 3.000,00 e gastou R$ 2.400,00), você deverá devolver a diferença (R$ 600,00) à empresa. 
> 
> A devolução deverá seguir a seguinte condição e prazo:
> 1. **Prazo:** No prazo de 5 dias úteis após o retorno da viagem.
> 2. **Forma:** Por meio de transferência para a conta indicada pelo setor financeiro.
> 
> Fontes: Chunk 013

**Referência esperada (enunciado):**

Devolver à empresa a diferença de R$ 600,00 em até 5 dias úteis após o retorno da viagem, por transferência para a conta indicada pelo setor financeiro.

---

### Pergunta 7 - Fora da base documental

**Pergunta:** A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?

**Chunks esperados:** Nenhum (fora da base)

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `001` | Objetivo e abrangencia | 0.7499 | 0.0/10 | O trecho trata apenas do objetivo e da abrangência da política de viagens, sem mencionar acompanhantes. |
| 2 | `007` | Transporte terrestre | 0.7362 | 0.0/10 | O trecho aborda apenas o reembolso de transporte terrestre e uso de veículo particular, sem menção a acompanhantes. |
| 3 | `003` | Aprovacao de viagens | 0.7023 | 0.0/10 | O trecho descreve os níveis de aprovação necessários para as viagens, sem tratar de acompanhantes. |
| 4 | `002` | Solicitacao de viagens | 0.6925 | 0.0/10 | O trecho explica o processo e os prazos para solicitação de viagens, sem mencionar acompanhantes. |
| 5 | `012` | Adiantamento de despesas | 0.6721 | 0.0/10 | O trecho trata das regras para adiantamento financeiro, não abordando a possibilidade de levar acompanhantes. |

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
| 1 | `014` | Viagens emergenciais | 0.8052 | 10.0/10 | Responde diretamente à pergunta, confirmando que a antecedência mínima pode ser dispensada em emergências, desde que justificada formalmente e aprovada pelo gestor. |
| 2 | `002` | Solicitacao de viagens | 0.7628 | 6.0/10 | Traz o contexto da regra geral de 7 dias de antecedência, mas o trecho 014 trata especificamente da exceção para emergências. |
| 3 | `012` | Adiantamento de despesas | 0.7049 | 2.0/10 | Trata de adiantamento financeiro e não sobre a antecedência para solicitar a viagem. |
| 4 | `003` | Aprovacao de viagens | 0.6760 | 3.0/10 | Fala sobre aprovação de gestores e diretoria, mas não aborda a regra de prazo ou urgência para solicitação. |
| 5 | `001` | Objetivo e abrangencia | 0.6693 | 0.0/10 | Apenas apresenta o objetivo geral da política de viagens corporativas. |

**Chunks enviados ao LLM:** 014, 002, 003

**Resposta gerada:**

> Sim, você pode solicitar a viagem sem cumprir a antecedência mínima de 7 dias, pois a política prevê que, em situações excepcionais que exijam deslocamento imediato (viagens emergenciais), a antecedência mínima poderá ser dispensada. 
> 
> No entanto, para que isso ocorra, você deve atender às seguintes condições, restrições e aprovações:
> 1. A viagem emergencial deverá ser justificada formalmente.
> 2. A viagem deverá ser aprovada pelo gestor imediato.
> 3. As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.
> 
> Fontes: Chunk 014, Chunk 002, Chunk 003

**Referência esperada (enunciado):**

Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias pode ser dispensada, desde que haja justificativa formal e aprovação do gestor imediato. As demais regras de prestação de contas e comprovação continuam valendo.

---

### Pergunta 9 - Prazos de processamento

**Pergunta:** Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?

**Chunks esperados:** 011

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `011` | Analise e pagamento dos reembolsos | 0.8077 | 10.0/10 | Responde diretamente à pergunta informando os prazos para análise (10 dias úteis) e pagamento (5 dias úteis). |
| 2 | `010` | Prazo para prestacao de contas | 0.7279 | 2.0/10 | Trata do prazo para o colaborador enviar a prestação de contas, e não do prazo da empresa para analisar e pagar. |
| 3 | `015` | Responsabilidades do colaborador | 0.6818 | 0.0/10 | Fala sobre as responsabilidades gerais do colaborador, sem mencionar prazos de análise ou pagamento. |
| 4 | `013` | Devolucao de valores nao utilizados | 0.6628 | 0.0/10 | Trata da devolução de valores não utilizados pelo colaborador, sem relação com o pagamento de reembolsos. |
| 5 | `002` | Solicitacao de viagens | 0.6431 | 0.0/10 | Trata da solicitação prévia de viagens, sem relação com a prestação de contas ou pagamento. |

**Chunks enviados ao LLM:** 011

**Resposta gerada:**

> Com base na política de viagens corporativas e reembolsos, os prazos são os seguintes:
> 
> 1. **Análise das despesas:** O setor financeiro terá até **10 dias úteis**, contados a partir do recebimento da prestação de contas completa, para analisar as despesas.
> 2. **Pagamento:** Após a aprovação da análise, o pagamento será realizado em até **5 dias úteis**, por meio de depósito na conta bancária cadastrada pelo colaborador.
> 
> Fontes: Chunk 011

**Referência esperada (enunciado):**

O setor financeiro tem até 10 dias úteis após o recebimento da prestação completa para analisar e até 5 dias úteis após a aprovação para pagar (máximo de até 15 dias úteis).

---
