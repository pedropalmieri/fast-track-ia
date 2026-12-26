# Front-end do Chat em React (`frontend/`)

- **Autor:** Pedro Palmieri (`pedropalmieri`)
- **Endereço local:** `http://localhost:8000/` (servido diretamente pela API FastAPI em `api.py`)
- **Contrato das rotas consumidas:** [../CONTRATO_API.md](../CONTRATO_API.md)

Esta pasta contém uma interface web de chat feita com **React 18** para facilitar a demonstração e o teste interativo do Assistente Corporativo no navegador, com suporte a múltiplas conversas salvas por `conversation_id`.

---

## 1. Por que fiz sem Node.js / Vite

Escolhi usar **React 18** carregado diretamente em [index.html](index.html) com `React.createElement` em [app.js](app.js) por dois motivos simples:
- quem clonar o repositório só precisa de **Python** (não precisa instalar Node.js nem baixar `node_modules`);
- um único comando (`uvicorn api:app --reload`) já sobe a API, o Swagger (`/docs`) e o chat web (`/`).

---

## 2. O que cada arquivo faz

| Arquivo | Papel |
|---|---|
| [index.html](index.html) | Estrutura HTML da página, carrega a fonte `Inter`, o React 18 / ReactDOM 18, [styles.css](styles.css) e [app.js](app.js) |
| [app.js](app.js) | Toda a lógica em React (`useState`, `useEffect`, `useRef`), comunicação com a API via `fetch` e renderização dos componentes |
| [styles.css](styles.css) | Layout responsivo de duas colunas (barra lateral escura + área de chat clara), bolhas de mensagem, pills de status e animação de carregamento |

---

## 3. Componentes e funções em `app.js`

- **`EXEMPLOS`**: lista com 4 perguntas prontas para demonstração rápida na tela inicial (`Pergunta direta`, `Múltiplos chunks`, `Cálculo de regra` e `Fora da base / RF07`).
- **`renderTextoFormatado(texto)`**: transforma trechos entre `**...**` em `<strong>` usando `React.createElement`, sem usar `innerHTML` (evitando risco de XSS).
- **`Mensagem({ item, ehUltima, onSugestao, desabilitado })`**: desenha cada bolha do chat com avatar (`PP` para o colaborador, `IA` para o assistente), tags das fontes (`Chunk 005`, `Chunk 006`), o bloco expansível **"Ver rastreio do RAG"** com mini barras visuais de similaridade vetorial (`%`), nota do reranker (`/10`), selo **Aprovado / Descartado**, justificativa e os **chips clicáveis de continuidade** (*"Quer continuar por aqui?"*) na última resposta do assistente.
- **`App()`**: componente principal que controla:
  - lista de conversas da sessão (`conversas`) e conversa selecionada (`conversaAtivaId`);
  - histórico de mensagens da conversa aberta (`mensagens`);
  - controles de `Top-K` (`3`, `5` ou `8`) e `Reranking ativo (RF04)`;
  - status da base (`chunks_indexados` e modelo Gemini) e botão **"Indexar base"** quando o ChromaDB está zerado;
  - botão para copiar o `conversation_id` ativo para a área de transferência (prático para colar direto no Postman ou Swagger);
  - botão **"Qualidade e Busca Vetorial"** no rodapé da barra lateral, que abre um modal com **2 abas**:
    - **Aba 1 (`Scorecard & 9 Perguntas`):** consulta `GET /evaluation/latest` e mostra a sincronização do ChromaDB (`precisa_reindexar`), KPIs (`Recall@5`, `Top-1`, `Redução de ruído`, `Fatos`, `Juiz LLM`), recomendações e a tabela das 9 perguntas com botão **"Ver ranking"** em cada linha;
    - **Aba 2 (`Raio-X da Busca Vetorial & Ranking`):** compara lado a lado a **Etapa 1 (Busca Vetorial no ChromaDB)** e a **Etapa 2 (Pós-Reranking no Gemini)** com barras horizontais, badges de variação de posição (`↑ +3`, `↓ -2`, `=`), funil de corte e simulador ao vivo via `POST /debug/retrieval` (configurando `Top-K`, `Nota de corte` e `Reranking`).

---

## 4. Fluxo de interação (o que o front chama na API)

1. **Ao abrir `http://localhost:8000/`:**
   - chama `GET /health` para preencher os selos de status (`15/15 chunks` e modelo `gemini-3.5-flash-lite`);
   - chama `GET /conversations` para listar as conversas salvas do usuário `pedropalmieri` e abre a mais recente automaticamente via `GET /conversations/{conversation_id}`.
2. **Ao clicar em `+ Nova conversa`:**
   - chama `POST /conversations`, recebe um novo `conversation_id`, coloca a conversa no topo da barra lateral e limpa a tela de mensagens.
3. **Ao enviar uma pergunta (digitando ou clicando em um card de exemplo):**
   - se ainda não houver conversa ativa, cria uma com `POST /conversations`;
   - envia `POST /conversations/{conversation_id}/messages` com `pergunta`, `top_k` e `usar_rerank`;
   - exibe o indicador animado (*"Consultando ChromaDB e gerando resposta..."*);
   - ao receber o JSON de volta, renderiza a resposta, as tags das fontes, o rastreio dos chunks avaliados e atualiza a barra lateral (que passa a mostrar o início da 1ª pergunta como título da conversa).
4. **Ao clicar em outra conversa na barra lateral:**
   - chama `GET /conversations/{conversation_id}` e recarrega todas as mensagens salvas no SQLite para aquele chat.
5. **Ao clicar em `×` em uma conversa:**
   - chama `DELETE /conversations/{conversation_id}` e remove a conversa da barra lateral e do SQLite.
6. **Se o ChromaDB estiver vazio (`0/15 chunks`):**
   - aparece o botão **"Indexar base"** no topo; ao clicar, ele chama `POST /index` com `{"reset": true}` e atualiza o selo para `15/15 chunks`.
7. **Ao clicar em "Qualidade e Busca Vetorial" na barra lateral:**
   - chama `GET /evaluation/latest` e abre o modal com o scorecard das 9 perguntas e a aba interativa **Raio-X da Busca Vetorial & Ranking** (onde é possível inspecionar qualquer uma das 9 perguntas ou simular perguntas novas ao vivo com `POST /debug/retrieval`).

---

## 5. Logs e guardrails no front-end

- **Logs automáticos (`apiFetch` e `logFront`):** cada chamada de rota (`GET /health`, `/conversations`, `/messages`, `/index`, `DELETE`) registra início, status HTTP, tempo em milissegundos e o cabeçalho `X-Request-ID` devolvido pela API no console do navegador (`F12 → Console`) e em `window.__assistenteLogs`. O mesmo `request_id` aparece no rodapé de cada resposta no chat e no arquivo `logs/assistente.log` do back-end.
- **Guardrails de interface:**
  - `maxLength: 1000` + contador de caracteres (`0/1000`) sincronizado com o limite da API;
  - bloqueio de envio quando o ChromaDB está vazio (`0/15 chunks`), orientando a clicar em **"Indexar base"**;
  - proteção contra duplo envio enquanto `carregando === true`;
  - timeout de 45 segundos via `AbortController` para não travar a tela em caso de falha de rede;
  - selo visual **"Guardrail de segurança ativado"** quando o back-end sinaliza `bloqueado_guardrail: true`.

---

## 6. Como subir o front-end junto com o back-end

Como a API FastAPI já serve a pasta `frontend/` na rota `/`, basta um único comando dentro de `desafios/assistente-corporativo/` com a `.venv` ativada:

```bash
uvicorn api:app --reload
```

- Chat em React: http://localhost:8000/
- Swagger das rotas: http://localhost:8000/docs
- Status do índice: http://localhost:8000/index/status
