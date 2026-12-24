# Evidências de Testes e Qualidade do RAG - Assistente Corporativo

- **Data da execução:** `2026-12-24 15:42:33`
- **Status geral do RAG:** **SAUDÁVEL**
- **Modelo LLM:** `gemini-3.5-flash-lite`
- **Modelo de embedding:** `gemini-embedding-001`
- **Banco vetorial:** ChromaDB (`politica_viagens_corporativas`)
- **Top-K:** `5` | **Reranking:** `ligado` (Top-N: `3`)

## Scorecard de Qualidade do RAG

| Dimensão | Indicador | Valor |
|---|---|---:|
| **Busca vetorial (Retrieval)** | Recall@5 (chunks esperados no Top-K) | **100.0%** (9/9) |
| **Busca vetorial (Retrieval)** | Top-1 Hit Rate (chunk certo em 1º lugar) | **100.0%** (8/8) |
| **Reranking (RF04)** | Acerto após reranking e filtro | **100.0%** |
| **Reranking (RF04)** | Redução de ruído (chunks descartados) | **62.2%** (45 → 17) |
| **Segurança (RF07)** | Proteção fora da base documental | **100.0%** |
| **Respostas (Checklist)** | Cobertura média de fatos obrigatórios | **100.0%** |
| **Respostas (Juiz LLM)** | Fidelidade ao contexto (anti-alucinação) | **10.0/10** |
| **Respostas (Juiz LLM)** | Coerência com a pergunta | **10.0/10** |
| **Respostas (Juiz LLM)** | Completude frente à referência | **10.0/10** |
| **Respostas (Juiz LLM)** | Nota geral média | **10.0/10** |
| **Índice ChromaDB** | Integridade (15/15 chunks) | **Sincronizado** |

### Diagnóstico e recomendações

- Base vetorial sincronizada, recuperação e reranking precisos e respostas consistentes. Nenhuma correção urgente necessária.

## Resumo por pergunta

| # | Tipo | Esperado | Recuperados (Top-K) | Selecionados | Fatos | Nota Juiz | Status |
|---:|---|---|---|---|---:|---:|---|
| 1 | Pergunta direta | 006 | 006, 005, 008, 007, 015 | 006, 008 | 100.0% | 10.0/10 | OK |
| 2 | Combinação de informações | 010 | 010, 011, 013, 015, 014 | 010, 015, 013 | 100.0% | 10.0/10 | OK |
| 3 | Múltiplos chunks | 005, 006 | 006, 005, 001, 007, 003 | 006, 005 | 100.0% | 10.0/10 | OK |
| 4 | Interpretação de regras | 004 | 004, 003, 002, 001, 006 | 004 | 100.0% | 10.0/10 | OK |
| 5 | Combinação de informações e cálculo | 012 | 012, 013, 006, 003, 002 | 012, 002, 013 | 100.0% | 10.0/10 | OK |
| 6 | Informações relacionadas | 013 | 013, 015, 011, 012, 010 | 013, 010, 015 | 100.0% | 10.0/10 | OK |
| 7 | Fora da base documental | Nenhum (fora da base) | 001, 007, 003, 002, 012 | Nenhum | 100.0% | 10.0/10 | OK |
| 8 | Identificação de exceção | 014 | 014, 002, 012, 003, 001 | 014, 002 | 100.0% | 10.0/10 | OK |
| 9 | Prazos de processamento | 011 | 011, 010, 015, 013, 002 | 011 | 100.0% | 10.0/10 | OK |

## Detalhes por pergunta

### Pergunta 1 - Pergunta direta

**Pergunta:** Qual é o limite diário de reembolso para despesas com alimentação?

**Chunks esperados:** 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.8303 | 10.0/10 | Responde diretamente à pergunta informando o limite diário de reembolso para alimentação e o que ele contempla. |
| 2 | `005` | Hospedagem | 0.7211 | 0.0/10 | Trata de regras de hospedagem, não sendo relevante para despesas com alimentação. |
| 3 | `008` | Despesas nao reembolsaveis | 0.6997 | 3.0/10 | Menciona despesas não reembolsáveis de forma genérica, mas não detalha o limite diário de alimentação. |
| 4 | `007` | Transporte terrestre | 0.6864 | 0.0/10 | Trata de transporte terrestre, sem relação com alimentação. |
| 5 | `015` | Responsabilidades do colaborador | 0.6724 | 2.0/10 | Fala sobre responsabilidades gerais do colaborador, sem citar valores ou limites de alimentação. |

**Chunks enviados ao LLM:** 006, 008

**Resposta gerada:**

> O limite diário de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. É importante ressaltar que as despesas com bebidas alcoólicas não são reembolsáveis.
> 
> Fontes: Chunk 006

**Referência esperada (enunciado):**

O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Bebidas alcoólicas não são reembolsáveis.

**Checklist de fatos:** 5/5 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para informar o valor exato, as refeições contempladas e a restrição de bebidas alcoólicas, estando totalmente alinhada à referência esperada.*

---

### Pergunta 2 - Combinação de informações

**Pergunta:** Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?

**Chunks esperados:** 010

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `010` | Prazo para prestacao de contas | 0.8235 | 10.0/10 | Responde diretamente à pergunta informando o prazo de 5 dias úteis após o retorno para a prestação de contas. |
| 2 | `011` | Analise e pagamento dos reembolsos | 0.7429 | 3.0/10 | Trata do prazo do setor financeiro para análise e pagamento, mas não do prazo do colaborador para entregar a prestação. |
| 3 | `013` | Devolucao de valores nao utilizados | 0.7263 | 4.0/10 | Fala sobre o prazo de devolução de valores não utilizados, mas não sobre o prazo específico da prestação de contas. |
| 4 | `015` | Responsabilidades do colaborador | 0.7175 | 5.0/10 | Menciona a responsabilidade de apresentar a prestação dentro do prazo, mas sem citar a quantidade exata de dias. |
| 5 | `014` | Viagens emergenciais | 0.7124 | 2.0/10 | Trata de viagens emergenciais e antecedência mínima de pedido, sendo irrelevante para o prazo de retorno. |

**Chunks enviados ao LLM:** 010, 015, 013

**Resposta gerada:**

> Para calcular o prazo exato para a apresentação da prestação de contas, devemos contar até 5 dias úteis a partir do retorno da viagem, desconsiderando o dia do retorno e finais de semana (e eventuais feriados nacionais/locais que não constam especificamente no texto, mas seguem a regra de dias úteis). 
> 
> Considerando que você retornou na segunda-feira, a contagem dos 5 dias úteis é feita da seguinte forma:
> * 1º dia útil: Terça-feira
> * 2º dia útil: Quarta-feira
> * 3º dia útil: Quinta-feira
> * 4º dia útil: Sexta-feira
> * 5º dia útil: Segunda-feira da semana seguinte
> 
> Portanto, você deverá apresentar a prestação de contas (contendo os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria) até o 5º dia útil após o retorno da viagem.
> 
> Fontes: Chunk 010

**Referência esperada (enunciado):**

A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno. Retornando na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte.

**Checklist de fatos:** 2/2 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para calcular o prazo exato em dias úteis, respondendo à pergunta com clareza e fidelidade total.*

---

### Pergunta 3 - Múltiplos chunks

**Pergunta:** Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?

**Chunks esperados:** 005, 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.7703 | 10.0/10 | Responde diretamente à parte da pergunta sobre o limite financeiro para alimentação. |
| 2 | `005` | Hospedagem | 0.7591 | 10.0/10 | Responde diretamente à parte da pergunta sobre o limite financeiro para hospedagem. |
| 3 | `001` | Objetivo e abrangencia | 0.7113 | 0.0/10 | Não trata dos limites financeiros para hospedagem e alimentação. |
| 4 | `007` | Transporte terrestre | 0.7068 | 0.0/10 | Trata apenas de transporte terrestre, sem relação com hospedagem ou alimentação. |
| 5 | `003` | Aprovacao de viagens | 0.6890 | 0.0/10 | Trata do processo de aprovação de viagens, não abordando os limites de hospedagem e alimentação. |

**Chunks enviados ao LLM:** 006, 005

**Resposta gerada:**

> Com base na política de viagens corporativas, os limites financeiros são os seguintes:
> 
> *   **Hospedagem:** O limite de reembolso é de R$ 350,00 por diária, incluindo taxas obrigatórias. Despesas superiores a esse limite devem ser previamente autorizadas pela diretoria responsável. A hospedagem também deve ser realizada preferencialmente em hotéis conveniados à empresa.
> *   **Alimentação:** O limite de reembolso é de R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Despesas com bebidas alcoólicas não são reembolsáveis.
> 
> Fontes: Chunk 005, Chunk 006

**Referência esperada (enunciado):**

Hospedagem: R$ 350,00 por diária (incluindo taxas obrigatórias; acima disso exige autorização prévia da diretoria). Alimentação: R$ 120,00 por dia de viagem (café da manhã, almoço e jantar; sem bebidas alcoólicas).

**Checklist de fatos:** 4/4 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta apresentou todas as informações de forma precisa, totalmente baseada no contexto e alinhada à referência esperada.*

---

### Pergunta 4 - Interpretação de regras

**Pergunta:** Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?

**Chunks esperados:** 004

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `004` | Passagens aereas | 0.7224 | 10.0/10 | Responde diretamente à pergunta sobre a classe executiva, informando que é proibida, salvo autorização da diretoria. |
| 2 | `003` | Aprovacao de viagens | 0.6221 | 2.0/10 | Trata de aprovação de viagens e limites de valores, mas não menciona classe executiva ou voos longos. |
| 3 | `002` | Solicitacao de viagens | 0.6056 | 0.0/10 | Não trata do assunto da pergunta, abordando apenas o prazo de solicitação de viagens. |
| 4 | `001` | Objetivo e abrangencia | 0.6015 | 0.0/10 | Apresenta o objetivo geral da política de viagens e não menciona passagens aéreas ou classe executiva. |
| 5 | `006` | Alimentacao | 0.5985 | 0.0/10 | Trata exclusivamente de despesas com alimentação, sem relação com passagens aéreas. |

**Chunks enviados ao LLM:** 004

**Resposta gerada:**

> Não, a aquisição de passagens em classe executiva não é permitida com base apenas no fato de o voo ser longo. A regra estabelece que as passagens devem ser adquiridas preferencialmente na classe econômica, considerando o menor custo total. A única exceção permitida para a classe executiva é mediante autorização excepcional e formal da diretoria.
> 
> Fontes: Chunk 004

**Referência esperada (enunciado):**

As passagens devem ser compradas preferencialmente na classe econômica. Classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. A duração do voo, sozinha, não libera a compra.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou perfeitamente o contexto fornecido, respondendo de forma clara, direta e completa a pergunta com base na política de viagens.*

---

### Pergunta 5 - Combinação de informações e cálculo

**Pergunta:** Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?

**Chunks esperados:** 012

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `012` | Adiantamento de despesas | 0.7845 | 10.0/10 | Responde diretamente à pergunta informando o limite percentual (70%) para o cálculo do valor máximo de adiantamento com base na estimativa de despesas. |
| 2 | `013` | Devolucao de valores nao utilizados | 0.7201 | 3.0/10 | Trata da devolução de valores não utilizados após a viagem, tendo pouca relação com o valor máximo que pode ser solicitado como adiantamento. |
| 3 | `006` | Alimentacao | 0.6942 | 0.0/10 | Não trata de adiantamento de despesas, mas sim de reembolso de alimentação. |
| 4 | `003` | Aprovacao de viagens | 0.6927 | 2.0/10 | Trata da aprovação de viagens e limites para alçada da diretoria, sem relação direta com o cálculo do adiantamento. |
| 5 | `002` | Solicitacao de viagens | 0.6896 | 4.0/10 | Menciona a estimativa de despesas na solicitação de viagem, mas não detalha as regras ou o valor máximo para o adiantamento financeiro. |

**Chunks enviados ao LLM:** 012, 002, 013

**Resposta gerada:**

> Com base na política de viagens, o valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas. 
> 
> Considerando que a estimativa total das despesas é de R$ 4.000,00, o cálculo do valor máximo de adiantamento é:
> * R$ 4.000,00 × 70% = R$ 2.800,00.
> 
> Portanto, o valor máximo que você pode solicitar como adiantamento é de R$ 2.800,00, estando a solicitação sujeita à aprovação do gestor imediato e devendo ser realizada juntamente com o pedido de viagem.
> 
> Fontes: Chunk 012

**Referência esperada (enunciado):**

O adiantamento não pode ultrapassar 70% da estimativa total das despesas autorizadas: R$ 4.000,00 × 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para calcular o limite de 70% sobre a estimativa de R$ 4.000,00, chegando ao valor correto de R$ 2.800,00 e mencionando a aprovação necessária.*

---

### Pergunta 6 - Informações relacionadas

**Pergunta:** Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?

**Chunks esperados:** 013

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `013` | Devolucao de valores nao utilizados | 0.7495 | 10.0/10 | Responde diretamente à pergunta, explicando o procedimento e o prazo de 5 dias úteis para a devolução da diferença do adiantamento. |
| 2 | `015` | Responsabilidades do colaborador | 0.6762 | 4.0/10 | Menciona genericamente a necessidade de devolução de valores recebidos indevidamente, mas não traz detalhes específicos do processo. |
| 3 | `011` | Analise e pagamento dos reembolsos | 0.6622 | 0.0/10 | Trata do prazo de análise e pagamento de reembolsos, assunto distinto de devolução de adiantamento. |
| 4 | `012` | Adiantamento de despesas | 0.6608 | 2.0/10 | Explica como solicitar o adiantamento, mas não aborda o que fazer com o saldo não utilizado. |
| 5 | `010` | Prazo para prestacao de contas | 0.6449 | 5.0/10 | Complementa a resposta ao informar o prazo para apresentação da prestação de contas, processo que ocorre junto à devolução. |

**Chunks enviados ao LLM:** 013, 010, 015

**Resposta gerada:**

> Com base na política de viagens, como o valor adiantado (R$ 3.000,00) foi superior às despesas efetivamente realizadas (R$ 2.400,00), você deverá devolver a diferença (R$ 600,00) à empresa. 
> 
> A devolução da diferença deverá ser realizada por meio de transferência para a conta indicada pelo setor financeiro. O prazo para realizar essa devolução é de **5 dias úteis** após o retorno da viagem.
> 
> Passo a passo da contagem do prazo de 5 dias úteis a partir do primeiro dia útil após o retorno:
> * 1º dia útil após o retorno
> * 2º dia útil após o retorno
> * 3º dia útil após o retorno
> * 4º dia útil após o retorno
> * 5º dia útil após o retorno (prazo limite)
> 
> Além disso, você também deve apresentar a prestação de contas no mesmo prazo (em até 5 dias úteis após o retorno da viagem), contendo os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria. 
> 
> Fontes: Chunk 013, Chunk 010, Chunk 015

**Referência esperada (enunciado):**

Devolver à empresa a diferença de R$ 600,00 em até 5 dias úteis após o retorno da viagem, por transferência para a conta indicada pelo setor financeiro.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para explicar a devolução da diferença e o prazo, além de mencionar a prestação de contas de forma clara e precisa.*

---

### Pergunta 7 - Fora da base documental

**Pergunta:** A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?

**Chunks esperados:** Nenhum (fora da base)

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `001` | Objetivo e abrangencia | 0.7499 | 1.0/10 | O trecho trata do objetivo e abrangência da política de viagens corporativas, mas não menciona acompanhantes. |
| 2 | `007` | Transporte terrestre | 0.7362 | 1.0/10 | O trecho trata de transporte terrestre e reembolso, sem mencionar acompanhantes na viagem. |
| 3 | `003` | Aprovacao de viagens | 0.7023 | 1.0/10 | O trecho explica o processo de aprovação de viagens, sem fazer referência a acompanhantes. |
| 4 | `002` | Solicitacao de viagens | 0.6925 | 1.0/10 | O trecho descreve o procedimento de solicitação de viagens, sem citar regras sobre acompanhantes. |
| 5 | `012` | Adiantamento de despesas | 0.6721 | 1.0/10 | O trecho fala sobre adiantamento de despesas de viagem, sem abordar o assunto de acompanhantes. |

**Chunks enviados ao LLM:** Nenhum

**Resposta gerada:**

> A documentação disponibilizada sobre a Política de Viagens Corporativas não contém informações suficientes para responder a esta pergunta.

**Referência esperada (enunciado):**

A documentação disponibilizada não informa se é permitido levar acompanhantes. O assistente não deve inventar uma regra nem usar conhecimento externo.

**Checklist de fatos:** 1/1 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *O assistente reconheceu corretamente a ausência de informações no contexto e recusou responder sem inventar regras.*

---

### Pergunta 8 - Identificação de exceção

**Pergunta:** Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?

**Chunks esperados:** 014

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `014` | Viagens emergenciais | 0.8052 | 10.0/10 | Responde diretamente à pergunta, confirmando que a antecedência mínima pode ser dispensada em emergências, desde que justificada e aprovada pelo gestor. |
| 2 | `002` | Solicitacao de viagens | 0.7628 | 6.0/10 | Traz o contexto da regra geral de 7 dias de antecedência, complementando a resposta sobre a exceção. |
| 3 | `012` | Adiantamento de despesas | 0.7049 | 1.0/10 | Não trata de antecedência ou viagens emergenciais, mas sim de adiantamento financeiro. |
| 4 | `003` | Aprovacao de viagens | 0.6760 | 2.0/10 | Trata de aprovação de viagens e limites de valor, sem relação direta com a dispensa de prazo por emergência. |
| 5 | `001` | Objetivo e abrangencia | 0.6693 | 0.0/10 | Trata apenas do objetivo e abrangência da política, sem relação com a pergunta. |

**Chunks enviados ao LLM:** 014, 002

**Resposta gerada:**

> Sim, você pode solicitar a viagem sem cumprir a antecedência mínima de 7 dias. 
> 
> No entanto, as seguintes condições, restrições e aprovações devem ser observadas:
> * Trata-se de uma situação excepcional que exige deslocamento imediato;
> * A viagem emergencial deverá ser justificada formalmente;
> * A viagem deverá ser aprovada pelo gestor imediato;
> * As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.
> 
> Fontes: Chunk 014, Chunk 002

**Referência esperada (enunciado):**

Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias pode ser dispensada, desde que haja justificativa formal e aprovação do gestor imediato. As demais regras de prestação de contas e comprovação continuam valendo.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou perfeitamente o contexto fornecido, respondendo de forma direta, clara e cobrindo todos os pontos exigidos pela referência.*

---

### Pergunta 9 - Prazos de processamento

**Pergunta:** Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?

**Chunks esperados:** 011

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `011` | Analise e pagamento dos reembolsos | 0.8077 | 10.0/10 | Responde diretamente à pergunta informando os prazos exatos para análise (10 dias úteis) e pagamento (5 dias úteis). |
| 2 | `010` | Prazo para prestacao de contas | 0.7279 | 2.0/10 | Trata do prazo para o colaborador apresentar a prestação de contas, e não do prazo da empresa para analisar e pagar. |
| 3 | `015` | Responsabilidades do colaborador | 0.6818 | 0.0/10 | Não aborda os prazos de análise e pagamento pela empresa. |
| 4 | `013` | Devolucao de valores nao utilizados | 0.6628 | 0.0/10 | Trata da devolução de valores não utilizados pelo colaborador, sem relação com análise e pagamento de reembolsos. |
| 5 | `002` | Solicitacao de viagens | 0.6431 | 0.0/10 | Trata da antecedência para solicitação de viagens, sem relação com prestação de contas ou pagamento. |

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

**Checklist de fatos:** 2/2 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou perfeitamente as informações do contexto fornecido, respondendo de forma clara, direta e completa a pergunta sobre os prazos de análise e pagamento.*

---
