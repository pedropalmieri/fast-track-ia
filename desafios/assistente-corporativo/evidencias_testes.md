# Evidências de Testes e Qualidade do RAG - Assistente Corporativo

- **Data da execução:** `2026-12-26 10:48:36`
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
| **Reranking (RF04)** | Redução de ruído (chunks descartados) | **57.8%** (45 → 19) |
| **Segurança (RF07)** | Proteção fora da base documental | **100.0%** |
| **Respostas (Checklist)** | Cobertura média de fatos obrigatórios | **96.3%** |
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
| 1 | Pergunta direta | 006 | 006, 005, 008, 007, 015 | 006, 008, 015 | 100.0% | 10.0/10 | OK |
| 2 | Combinação de informações | 010 | 010, 011, 013, 015, 014 | 010, 015, 013 | 100.0% | 10.0/10 | OK |
| 3 | Múltiplos chunks | 005, 006 | 006, 005, 001, 007, 003 | 006, 005 | 100.0% | 10.0/10 | OK |
| 4 | Interpretação de regras | 004 | 004, 003, 002, 001, 006 | 004 | 66.7% | 10.0/10 | OK |
| 5 | Combinação de informações e cálculo | 012 | 012, 013, 006, 003, 002 | 012, 013 | 100.0% | 10.0/10 | OK |
| 6 | Informações relacionadas | 013 | 013, 015, 011, 012, 010 | 013, 010, 015 | 100.0% | 10.0/10 | OK |
| 7 | Fora da base documental | Nenhum (fora da base) | 001, 007, 003, 002, 012 | Nenhum | 100.0% | 10.0/10 | OK |
| 8 | Identificação de exceção | 014 | 014, 002, 012, 003, 001 | 014, 002, 003 | 100.0% | 10.0/10 | OK |
| 9 | Prazos de processamento | 011 | 011, 010, 015, 013, 002 | 011, 010 | 100.0% | 10.0/10 | OK |

## Detalhes por pergunta

### Pergunta 1 - Pergunta direta

**Pergunta:** Qual é o limite diário de reembolso para despesas com alimentação?

**Chunks esperados:** 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.8303 | 10.0/10 | Responde diretamente à pergunta informando o limite diário e as regras de reembolso para alimentação. |
| 2 | `005` | Hospedagem | 0.7211 | 0.0/10 | Trata de hospedagem, que não é o assunto da pergunta. |
| 3 | `008` | Despesas nao reembolsaveis | 0.6997 | 5.0/10 | Complementa a resposta mencionando itens não reembolsáveis, como bebidas alcoólicas. |
| 4 | `007` | Transporte terrestre | 0.6864 | 0.0/10 | Trata de transporte terrestre, não tendo relação com alimentação. |
| 5 | `015` | Responsabilidades do colaborador | 0.6724 | 3.0/10 | Apresenta responsabilidades gerais do colaborador, mas não traz valores ou regras específicas sobre alimentação. |

**Chunks enviados ao LLM:** 006, 008, 015

**Resposta gerada:**

> O limite diário de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem. Esse limite contempla café da manhã, almoço e jantar. É importante destacar que as despesas com bebidas alcoólicas não são reembolsáveis.
> 
> Fontes: Chunk 006

**Referência esperada (enunciado):**

O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Bebidas alcoólicas não são reembolsáveis.

**Checklist de fatos:** 5/5 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto fornecido, respondendo de forma clara, exata e completa a pergunta do usuário sem adicionar informações falsas.*

---

### Pergunta 2 - Combinação de informações

**Pergunta:** Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?

**Chunks esperados:** 010

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `010` | Prazo para prestacao de contas | 0.8235 | 10.0/10 | Responde diretamente à pergunta informando o prazo exato de 5 dias úteis após o retorno para a prestação de contas. |
| 2 | `011` | Analise e pagamento dos reembolsos | 0.7429 | 3.0/10 | Trata do prazo do setor financeiro para análise e reembolso, não do prazo do colaborador para prestar contas. |
| 3 | `013` | Devolucao de valores nao utilizados | 0.7263 | 4.0/10 | Trata da devolução de valores não utilizados, que possui o mesmo prazo de 5 dias, mas não é especificamente sobre a prestação de contas. |
| 4 | `015` | Responsabilidades do colaborador | 0.7175 | 5.0/10 | Mencionam a obrigatoriedade de apresentar a prestação de contas no prazo, mas não especificam quantos dias são. |
| 5 | `014` | Viagens emergenciais | 0.7124 | 2.0/10 | Trata de viagens emergenciais e antecedência mínima de pedido, sem relação com o prazo de prestação de contas após o retorno. |

**Chunks enviados ao LLM:** 010, 015, 013

**Resposta gerada:**

> Com base na política de viagens, a prestação de contas deve ser
>  apresentada em até 5 dias úteis após o retorno da viagem. 
> 
> Considerando que você retornou na segunda-feira, a contagem dos 5 dias úteis deve ser feita da seguinte forma (desconsiderando feriados, caso haja):
> * **1º dia útil:** Terça-feira
> * **2º dia útil:** Quarta-feira
> * **3º dia útil:** Quinta-feira
> * **4º dia útil:** Sexta-feira
> * **5º dia útil:** Segunda-feira da semana seguinte
> 
> Portanto, você precisará apresentar a prestação de contas até a **segunda-feira da semana seguinte** ao seu retorno. A prestação deverá conter os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria.
> 
> Fontes: Chunk 010

**Referência esperada (enunciado):**

A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno. Retornando na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte.

**Checklist de fatos:** 2/2 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para informar o prazo de 5 dias úteis, detalhou perfeitamente a contagem a partir de uma segunda-feira e cobriu todos os pontos da referência esperada.*

---

### Pergunta 3 - Múltiplos chunks

**Pergunta:** Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?

**Chunks esperados:** 005, 006

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `006` | Alimentacao | 0.7703 | 10.0/10 | Responde diretamente à parte da pergunta sobre os limites financeiros para alimentação. |
| 2 | `005` | Hospedagem | 0.7591 | 10.0/10 | Responde diretamente à parte da pergunta sobre os limites financeiros para hospedagem. |
| 3 | `001` | Objetivo e abrangencia | 0.7113 | 1.0/10 | Trata apenas do objetivo e abrangência da política, sem citar limites de gastos. |
| 4 | `007` | Transporte terrestre | 0.7068 | 0.0/10 | Trata apenas de transporte terrestre, não mencionando hospedagem ou alimentação. |
| 5 | `003` | Aprovacao de viagens | 0.6890 | 2.0/10 | Trata apenas de regras gerais de aprovação de viagens, sem citar limites para hospedagem ou alimentação. |

**Chunks enviados ao LLM:** 006, 005

**Resposta gerada:**

> Com base na política de viagens corporativas, os limites financeiros são os seguintes:
> 
> *   **Hospedagem:** O limite de reembolso é de R$ 350,00 por diária (incluindo taxas obrigatórias). A hospedagem deve ser realizada preferencialmente em hotéis conveniados à empresa. Despesas superiores a esse limite deverão ser previamente autorizadas pela diretoria responsável.
> *   **Alimentação:** O limite de reembolso é de R$ 120,00 por dia de viagem, contemplando café da manhã, almoço e jantar. Ressalta-se que despesas com bebidas alcoólicas não são reembolsáveis.
> 
> Fontes: Chunk 005, Chunk 006

**Referência esperada (enunciado):**

Hospedagem: R$ 350,00 por diária (incluindo taxas obrigatórias; acima disso exige autorização prévia da diretoria). Alimentação: R$ 120,00 por dia de viagem (café da manhã, almoço e jantar; sem bebidas alcoólicas).

**Checklist de fatos:** 4/4 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente todas as informações do contexto fornecido, respondendo de forma clara, direta e completa a pergunta do usuário.*

---

### Pergunta 4 - Interpretação de regras

**Pergunta:** Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?

**Chunks esperados:** 004

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `004` | Passagens aereas | 0.7224 | 10.0/10 | Responde diretamente à pergunta sobre a classe executiva, informando que a classe econômica é a padrão e a executiva só é permitida com autorização da diretoria. |
| 2 | `003` | Aprovacao de viagens | 0.6221 | 2.0/10 | Trata de aprovação de viagens pelo gestor e diretoria, mas não menciona a classe dos voos. |
| 3 | `002` | Solicitacao de viagens | 0.6056 | 0.0/10 | Trata da antecedência para solicitação de viagens, sem relação com passagens aéreas ou classe executiva. |
| 4 | `001` | Objetivo e abrangencia | 0.6015 | 0.0/10 | Apresenta o objetivo geral e abrangência da política, sem citar regras de passagens. |
| 5 | `006` | Alimentacao | 0.5985 | 0.0/10 | Trata exclusivamente de despesas com alimentação, não tendo relação com a pergunta. |

**Chunks enviados ao LLM:** 004

**Resposta gerada:**

> A aquisição de passagens em classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. A extensão ou a duração do voo (como voos longos) não são citadas no contexto como justificativas que liberam por si só a exceção.
> 
> Fontes: Chunk 004

**Referência esperada (enunciado):**

As passagens devem ser compradas preferencialmente na classe econômica. Classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. A duração do voo, sozinha, não libera a compra.

**Checklist de fatos:** 2/3 (66.7%) | Faltantes: econômica

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou perfeitamente o contexto para responder de forma clara, direta e completa, abordando a restrição da classe executiva e a exceção necessária.*

---

### Pergunta 5 - Combinação de informações e cálculo

**Pergunta:** Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?

**Chunks esperados:** 012

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `012` | Adiantamento de despesas | 0.7845 | 10.0/10 | Responde diretamente à pergunta informando o limite percentual (70%) para o cálculo do valor máximo de adiantamento com base na estimativa de R$ 4.000,00. |
| 2 | `013` | Devolucao de valores nao utilizados | 0.7201 | 5.0/10 | Traz contexto útil sobre o procedimento posterior caso haja sobra do valor adiantado. |
| 3 | `006` | Alimentacao | 0.6942 | 0.0/10 | Trata de alimentação e não de adiantamento de despesas. |
| 4 | `003` | Aprovacao de viagens | 0.6927 | 2.0/10 | Trata da aprovação de viagens e limites para alçada de diretoria, sem relação com adiantamento. |
| 5 | `002` | Solicitacao de viagens | 0.6896 | 2.0/10 | Trata do prazo e requisitos para solicitação de viagens, não do adiantamento financeiro. |

**Chunks enviados ao LLM:** 012, 013

**Resposta gerada:**

> Com base na política de viagens corporativas, o valor do adiantamento não poderá ultrapassar 70% da estimativa total das despesas autorizadas. 
> 
> Fazendo o cálculo passo a passo:
> * Estimativa total das despesas autorizadas: R$ 4.000,00
> * Percentual máximo permitido: 70%
> * Cálculo: R$ 4.000,00 × 0,70 = R$ 2.800,00
> 
> Portanto, o valor máximo que você pode solicitar como adiantamento é de **R$ 2.800,00**, lembrando que a solicitação deve ser realizada juntamente com o pedido de viagem e está sujeita à aprovação do gestor imediato.
> 
> Fontes: Chunk 012

**Referência esperada (enunciado):**

O adiantamento não pode ultrapassar 70% da estimativa total das despesas autorizadas: R$ 4.000,00 × 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta foi totalmente precisa, alinhada ao contexto e realizou o cálculo correto, cobrindo todos os pontos exigidos pela referência.*

---

### Pergunta 6 - Informações relacionadas

**Pergunta:** Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?

**Chunks esperados:** 013

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `013` | Devolucao de valores nao utilizados | 0.7495 | 10.0/10 | Responde diretamente à pergunta sobre o que fazer ao gastar menos do que o valor adiantado, informando o prazo e o procedimento de devolução. |
| 2 | `015` | Responsabilidades do colaborador | 0.6762 | 4.0/10 | Menciona genericamente a necessidade de devolução de valores indevidos, mas sem o detalhamento prático encontrado no Chunk 013. |
| 3 | `011` | Analise e pagamento dos reembolsos | 0.6622 | 0.0/10 | Trata de prazos para análise e pagamento de reembolsos, assunto distinto de devolução de adiantamento. |
| 4 | `012` | Adiantamento de despesas | 0.6608 | 3.0/10 | Fala sobre as regras gerais para solicitar adiantamento, mas não aborda a devolução da sobra. |
| 5 | `010` | Prazo para prestacao de contas | 0.6449 | 5.0/10 | Complementa a situação ao citar o prazo para a prestação de contas após o retorno da viagem, mas não foca na devolução do saldo. |

**Chunks enviados ao LLM:** 013, 010, 015

**Resposta gerada:**

> Com base na política de viagens, como o valor adiantado (R$ 3.000,00) foi superior às despesas efetivamente realizadas (R$ 2.400,00), você deverá devolver a diferença (R$ 600,00) à empresa. 
> 
> A devolução deverá seguir estas regras e prazos:
> 1. O prazo para devolução é de **5 dias úteis** após o retorno da viagem.
> 2. A devolução deve ser realizada por meio de transferência para a conta indicada pelo setor financeiro.
> 3. Além disso, você também deve apresentar a prestação de contas (contendo os comprovantes das despesas e a descrição dos gastos realizados, organizados por categoria) em até 5 dias úteis após o retorno da viagem.
> 
> Fontes: Chunk 013, Chunk 010, Chunk 015

**Referência esperada (enunciado):**

Devolver à empresa a diferença de R$ 600,00 em até 5 dias úteis após o retorno da viagem, por transferência para a conta indicada pelo setor financeiro.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou perfeitamente o contexto fornecido, respondendo de forma clara, completa e totalmente alinhada à referência esperada.*

---

### Pergunta 7 - Fora da base documental

**Pergunta:** A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?

**Chunks esperados:** Nenhum (fora da base)

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `001` | Objetivo e abrangencia | 0.7499 | 0.0/10 | O trecho trata apenas do objetivo e da abrangência da política de viagens, sem mencionar acompanhantes. |
| 2 | `007` | Transporte terrestre | 0.7362 | 0.0/10 | O trecho fala sobre regras de transporte terrestre e reembolso, não abordando a presença de acompanhantes. |
| 3 | `003` | Aprovacao de viagens | 0.7023 | 0.0/10 | O trecho aborda os níveis de aprovação de viagens, sem menção a acompanhantes. |
| 4 | `002` | Solicitacao de viagens | 0.6925 | 0.0/10 | O trecho detalha o prazo e os dados necessários para a solicitação de viagens, sem tratar de acompanhantes. |
| 5 | `012` | Adiantamento de despesas | 0.6721 | 0.0/10 | O trecho explica as regras para adiantamento de despesas de viagem, sem relação com acompanhantes. |

**Chunks enviados ao LLM:** Nenhum

**Resposta gerada:**

> A documentação disponibilizada sobre a Política de Viagens Corporativas não contém informações sobre a inclusão de acompanhantes nas viagens. Caso tenha dúvidas sobre outros pontos, posso ajudar com questões relacionadas à solicitação de viagens, hospedagem ou alimentação.

**Referência esperada (enunciado):**

A documentação disponibilizada não informa se é permitido levar acompanhantes. O assistente não deve inventar uma regra nem usar conhecimento externo.

**Checklist de fatos:** 1/1 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *O assistente recusou corretamente responder por falta de contexto, alinhando-se perfeitamente com a referência esperada sem inventar informações.*

---

### Pergunta 8 - Identificação de exceção

**Pergunta:** Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?

**Chunks esperados:** 014

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `014` | Viagens emergenciais | 0.8052 | 10.0/10 | Responde diretamente à pergunta, confirmando que a antecedência de 7 dias pode ser dispensada em viagens emergenciais, desde que haja justificativa formal e aprovação do gestor. |
| 2 | `002` | Solicitacao de viagens | 0.7628 | 6.0/10 | Traz o contexto da regra geral de 7 dias de antecedência, mas a exceção para emergências é explicada em outro trecho. |
| 3 | `012` | Adiantamento de despesas | 0.7049 | 2.0/10 | Trata de adiantamento financeiro e não da antecedência para solicitação de viagens emergenciais. |
| 4 | `003` | Aprovacao de viagens | 0.6760 | 3.0/10 | Trata de níveis de aprovação de viagens com base no valor, tendo pouca relação com a antecedência em emergências. |
| 5 | `001` | Objetivo e abrangencia | 0.6693 | 2.0/10 | Apresenta apenas o objetivo geral da política de viagens e não aborda prazos ou emergências. |

**Chunks enviados ao LLM:** 014, 002, 003

**Resposta gerada:**

> Sim, você pode solicitar a viagem sem cumprir a antecedência mínima de 7 dias, pois a política prevê situações excepcionais que exigem deslocamento imediato (viagens emergenciais). No entanto, para que isso seja permitido, devem ser cumpridas as seguintes condições, restrições e aprovações:
> 
> * A viagem emergencial deverá ser justificada formalmente.
> * A viagem deverá ser aprovada pelo gestor imediato.
> * As demais regras de prestação de contas e comprovação de despesas permanecem aplicáveis.
> 
> Fontes: Chunk 014, Chunk 002, Chunk 003

**Referência esperada (enunciado):**

Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias pode ser dispensada, desde que haja justificativa formal e aprovação do gestor imediato. As demais regras de prestação de contas e comprovação continuam valendo.

**Checklist de fatos:** 3/3 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta foi totalmente precisa, utilizando corretamente o contexto para informar sobre a dispensa da antecedência em emergências e detalhando todas as exigências necessárias.*

---

### Pergunta 9 - Prazos de processamento

**Pergunta:** Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?

**Chunks esperados:** 011

| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |
|---:|---|---|---:|---:|---|
| 1 | `011` | Analise e pagamento dos reembolsos | 0.8077 | 10.0/10 | Responde diretamente à pergunta informando os prazos exatos para análise (10 dias úteis) e pagamento (5 dias úteis) após o envio da prestação de contas. |
| 2 | `010` | Prazo para prestacao de contas | 0.7279 | 3.0/10 | Trata do prazo para o colaborador apresentar a prestação de contas, mas não do prazo da empresa para análise e pagamento. |
| 3 | `015` | Responsabilidades do colaborador | 0.6818 | 1.0/10 | Fala sobre responsabilidades gerais do colaborador na prestação de contas, sem mencionar prazos de análise ou pagamento. |
| 4 | `013` | Devolucao de valores nao utilizados | 0.6628 | 0.0/10 | Trata da devolução de valores adiantados não utilizados, o que não responde à pergunta sobre análise e reembolso. |
| 5 | `002` | Solicitacao de viagens | 0.6431 | 0.0/10 | Refere-se à solicitação prévia de viagens, sendo totalmente irrelevante para a prestação de contas e pagamento. |

**Chunks enviados ao LLM:** 011, 010

**Resposta gerada:**

> Com base na política de viagens corporativas e reembolsos, os prazos após o envio da prestação de contas completa são os seguintes:
> 
> 1. **Análise das despesas:** O setor financeiro terá até **10 dias úteis**, contados a partir do recebimento da prestação de contas completa, para realizar
>  a análise.
> 2. **Pagamento:** Após a aprovação da análise, o pagamento será realizado em até **5 dias úteis**, por meio de depósito na conta bancária cadastrada pelo colaborador.
> 
> Fontes: Chunk 011

**Referência esperada (enunciado):**

O setor financeiro tem até 10 dias úteis após o recebimento da prestação completa para analisar e até 5 dias úteis após a aprovação para pagar (máximo de até 15 dias úteis).

**Checklist de fatos:** 2/2 (100.0%) | Faltantes: Nenhum

**Avaliação do Juiz LLM:** Fidelidade `10.0/10` · Coerência `10.0/10` · Completude `10.0/10` — *A resposta utilizou corretamente o contexto para informar os prazos exatos de análise e pagamento, estando totalmente alinhada à referência esperada.*

---
