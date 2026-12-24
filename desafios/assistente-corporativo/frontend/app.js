const { useState, useEffect, useRef } = React;
const h = React.createElement;

const MAX_PERGUNTA_CHARS = 1000;
const REQUEST_TIMEOUT_MS = 45000;

const EXEMPLOS = [
  {
    tag: "Pergunta direta",
    texto: "Qual é o limite diário de reembolso para despesas com alimentação?",
  },
  {
    tag: "Múltiplos chunks",
    texto: "Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?",
  },
  {
    tag: "Cálculo de regra",
    texto: "Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?",
  },
  {
    tag: "Fora da base (RF07)",
    texto: "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?",
  },
];

// Log estruturado no console do navegador (F12 -> Console) com histórico em memória.
window.__assistenteLogs = window.__assistenteLogs || [];

function logFront(nivel, evento, detalhes = {}) {
  const registro = {
    hora: new Date().toLocaleTimeString("pt-BR"),
    nivel,
    evento,
    ...detalhes,
  };
  window.__assistenteLogs.push(registro);
  if (window.__assistenteLogs.length > 50) {
    window.__assistenteLogs.shift();
  }

  const fn =
    nivel === "error"
      ? console.error
      : nivel === "warn"
      ? console.warn
      : console.info;
  fn(`[Assistente Front | ${registro.hora}] ${evento}`, detalhes);
}

// Wrapper de fetch com timeout, leitura de X-Request-ID e log automático de toda rota.
async function apiFetch(url, options = {}) {
  const metodo = (options.method || "GET").toUpperCase();
  const inicio = performance.now();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  logFront("info", `REQ ${metodo} ${url}`);

  try {
    const resp = await fetch(url, { ...options, signal: controller.signal });
    const duracaoMs = Number((performance.now() - inicio).toFixed(1));
    const requestId = resp.headers.get("X-Request-ID") || "-";
    let dados = null;
    try {
      dados = await resp.json();
    } catch {
      dados = null;
    }

    logFront(resp.ok ? "info" : "warn", `RES ${metodo} ${url}`, {
      status: resp.status,
      requestId,
      duracaoMs,
    });

    if (!resp.ok) {
      const msg = (dados && dados.detail) || `Erro HTTP ${resp.status} ao consultar a API.`;
      throw new Error(msg);
    }

    return { dados, requestId, duracaoMs };
  } catch (erro) {
    const duracaoMs = Number((performance.now() - inicio).toFixed(1));
    if (erro.name === "AbortError") {
      logFront("error", `TIMEOUT ${metodo} ${url}`, { duracaoMs });
      throw new Error("A requisição demorou mais que o esperado. Tente novamente.");
    }
    logFront("error", `ERR ${metodo} ${url}`, { erro: erro.message, duracaoMs });
    throw erro;
  } finally {
    clearTimeout(timer);
  }
}

// Renderiza **negrito** de forma segura sem usar innerHTML.
function renderTextoFormatado(texto) {
  const partes = String(texto || "").split(/(\*\*[^*]+\*\*)/g);
  return partes.map((parte, idx) => {
    if (parte.startsWith("**") && parte.endsWith("**") && parte.length > 4) {
      return h("strong", { key: idx }, parte.slice(2, -2));
    }
    return parte;
  });
}

function Mensagem({ item }) {
  const ehUsuario = item.autor === "usuario";
  const fontes = item.fontes || [];
  const rerankeados = item.chunks_rerankeados || [];

  return h(
    "div",
    { className: ehUsuario ? "msg-row msg-row-user" : "msg-row" },
    h(
      "div",
      { className: ehUsuario ? "avatar avatar-user" : "avatar avatar-bot" },
      ehUsuario ? "PP" : "IA"
    ),
    h(
      "div",
      {
        className: ehUsuario
          ? "bubble bubble-user"
          : item.erro
          ? "bubble bubble-bot bubble-error"
          : "bubble bubble-bot",
      },
      item.bloqueado_guardrail &&
        h("div", { className: "guardrail-tag" }, "Guardrail de segurança ativado"),
      h("div", null, renderTextoFormatado(item.conteudo)),
      (fontes.length > 0 || rerankeados.length > 0 || item.requestId) &&
        h(
          "div",
          { className: "msg-footer" },
          fontes.length > 0 &&
            h(
              "div",
              { className: "sources" },
              h("span", { className: "sources-label" }, "Fontes:"),
              fontes.map((id) =>
                h("span", { key: id, className: "source-tag" }, `Chunk ${id}`)
              )
            ),
          rerankeados.length > 0 &&
            h(
              "details",
              { className: "details" },
              h(
                "summary",
                null,
                `Ver rastreio do RAG (${rerankeados.length} chunks avaliados)`
              ),
              h(
                "ul",
                { className: "chunk-list" },
                rerankeados.map((c) => {
                  const nota =
                    c.nota_rerank !== null && c.nota_rerank !== undefined
                      ? ` · rerank ${c.nota_rerank.toFixed(1)}/10`
                      : "";
                  const motivo = c.motivo_rerank ? ` — ${c.motivo_rerank}` : "";
                  return h(
                    "li",
                    { key: c.chunk_id },
                    h(
                      "span",
                      { className: "chunk-score" },
                      `Chunk ${c.chunk_id} (${c.titulo})`
                    ),
                    ` · sim. ${c.similaridade.toFixed(2)}${nota}${motivo}`
                  );
                })
              )
            ),
          item.requestId &&
            h(
              "div",
              { className: "req-meta" },
              `req: ${item.requestId} · ${item.duracaoMs} ms`
            )
        )
    )
  );
}

function App() {
  const [conversas, setConversas] = useState([]);
  const [conversaAtivaId, setConversaAtivaId] = useState(null);
  const [mensagens, setMensagens] = useState([]);
  const [pergunta, setPergunta] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [topK, setTopK] = useState(5);
  const [usarRerank, setUsarRerank] = useState(true);
  const [status, setStatus] = useState(null);
  const [indexando, setIndexando] = useState(false);
  const [copiado, setCopiado] = useState(false);
  const [modalQualidade, setModalQualidade] = useState(false);
  const [dadosQualidade, setDadosQualidade] = useState(null);
  const [carregandoQualidade, setCarregandoQualidade] = useState(false);
  const fimChatRef = useRef(null);

  async function abrirPainelQualidade() {
    setModalQualidade(true);
    setCarregandoQualidade(true);
    try {
      const { dados } = await apiFetch("/evaluation/latest");
      setDadosQualidade(dados);
    } catch {
      setDadosQualidade(null);
    } finally {
      setCarregandoQualidade(false);
    }
  }

  const conversaAtiva = conversas.find((c) => c.conversation_id === conversaAtivaId);

  async function carregarStatus() {
    try {
      const { dados } = await apiFetch("/health");
      setStatus(dados);
    } catch {
      setStatus(null);
    }
  }

  async function indexarBasePelaApi() {
    if (indexando) return;
    setIndexando(true);
    try {
      await apiFetch("/index", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true }),
      });
      await carregarStatus();
    } catch (erro) {
      setMensagens((prev) => [
        ...prev,
        { autor: "assistente", conteudo: `Erro ao indexar: ${erro.message}`, erro: true },
      ]);
    } finally {
      setIndexando(false);
    }
  }

  async function carregarConversas(selecionarPrimeira = false) {
    try {
      const { dados } = await apiFetch("/conversations");
      setConversas(dados.conversas || []);

      if (selecionarPrimeira && dados.conversas && dados.conversas.length > 0) {
        abrirConversa(dados.conversas[0].conversation_id);
      }
    } catch {
      // Erro já registrado no console por apiFetch.
    }
  }

  async function abrirConversa(conversationId) {
    setConversaAtivaId(conversationId);
    try {
      const { dados } = await apiFetch(`/conversations/${conversationId}`);
      setMensagens(dados.mensagens || []);
    } catch {
      setMensagens([]);
    }
  }

  async function criarNovaConversa() {
    try {
      const { dados: nova } = await apiFetch("/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      setConversas((prev) => [nova, ...prev]);
      setConversaAtivaId(nova.conversation_id);
      setMensagens([]);
      return nova.conversation_id;
    } catch {
      return null;
    }
  }

  async function removerConversa(event, conversationId) {
    event.stopPropagation();
    try {
      await apiFetch(`/conversations/${conversationId}`, { method: "DELETE" });
    } catch {
      return;
    }

    const restantes = conversas.filter((c) => c.conversation_id !== conversationId);
    setConversas(restantes);
    if (conversaAtivaId === conversationId) {
      if (restantes.length > 0) {
        abrirConversa(restantes[0].conversation_id);
      } else {
        setConversaAtivaId(null);
        setMensagens([]);
      }
    }
  }

  function copiarConversationId() {
    if (!conversaAtivaId || !navigator.clipboard) return;
    navigator.clipboard.writeText(conversaAtivaId).then(() => {
      setCopiado(true);
      logFront("info", "conversation_id copiado", { conversationId: conversaAtivaId });
      setTimeout(() => setCopiado(false), 1500);
    });
  }

  useEffect(() => {
    logFront("info", "Aplicação React iniciada");
    carregarStatus();
    carregarConversas(true);
  }, []);

  useEffect(() => {
    if (fimChatRef.current) {
      fimChatRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [mensagens, carregando]);

  async function enviarPergunta(textoEnviado) {
    const texto = (textoEnviado ?? pergunta).trim();
    if (!texto || carregando) return;

    if (texto.length > MAX_PERGUNTA_CHARS) {
      logFront("warn", "Guardrail front: pergunta excedeu limite", { tamanho: texto.length });
      setMensagens((prev) => [
        ...prev,
        {
          autor: "assistente",
          conteudo: `A pergunta excede o limite de ${MAX_PERGUNTA_CHARS} caracteres.`,
          erro: true,
        },
      ]);
      return;
    }

    if (status && status.chunks_indexados === 0) {
      logFront("warn", "Guardrail front: tentativa de consulta com ChromaDB vazio");
      setMensagens((prev) => [
        ...prev,
        {
          autor: "assistente",
          conteudo: "O ChromaDB ainda está vazio. Clique em 'Indexar base' no topo antes de perguntar.",
          erro: true,
        },
      ]);
      return;
    }

    setPergunta("");
    setCarregando(true);

    try {
      let idAtual = conversaAtivaId;
      if (!idAtual) {
        idAtual = await criarNovaConversa();
        if (!idAtual) throw new Error("Não foi possível criar uma nova conversa.");
      }

      setMensagens((prev) => [...prev, { autor: "usuario", conteudo: texto }]);

      const { dados, requestId, duracaoMs } = await apiFetch(
        `/conversations/${idAtual}/messages`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            pergunta: texto,
            top_k: Number(topK),
            usar_rerank: usarRerank,
          }),
        }
      );

      setMensagens((prev) => [
        ...prev,
        {
          autor: "assistente",
          conteudo: dados.resposta,
          fontes: dados.fontes,
          bloqueado_guardrail: dados.bloqueado_guardrail,
          chunks_rerankeados: dados.chunks_rerankeados,
          requestId,
          duracaoMs,
        },
      ]);

      carregarConversas(false);
    } catch (erro) {
      setMensagens((prev) => [
        ...prev,
        { autor: "assistente", conteudo: `Erro: ${erro.message}`, erro: true },
      ]);
    } finally {
      setCarregando(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    enviarPergunta();
  }

  return h(
    "div",
    { className: "layout" },

    /* Barra lateral */
    h(
      "aside",
      { className: "sidebar" },
      h(
        "div",
        { className: "brand" },
        h("span", { className: "brand-tag" }, "Fast Track IA · Desafio 2"),
        h("h2", null, "Assistente Corporativo"),
        h("p", null, "Política de Viagens e Reembolsos")
      ),

      h(
        "button",
        {
          type: "button",
          className: "new-chat-btn",
          onClick: criarNovaConversa,
          disabled: carregando,
        },
        "+ Nova conversa"
      ),

      h(
        "div",
        { className: "sidebar-section-label" },
        h("span", null, `Conversas (${conversas.length})`),
        h("span", null, status ? status.usuario_padrao : "pedropalmieri")
      ),

      h(
        "div",
        { className: "conv-list" },
        conversas.length === 0
          ? h(
              "div",
              { className: "conv-empty" },
              "Nenhuma conversa ainda. Clique em + Nova conversa ou escolha um exemplo ao lado para começar."
            )
          : conversas.map((conv) =>
              h(
                "div",
                {
                  key: conv.conversation_id,
                  className:
                    conv.conversation_id === conversaAtivaId
                      ? "conv-item conv-item-active"
                      : "conv-item",
                  onClick: () => abrirConversa(conv.conversation_id),
                },
                h(
                  "div",
                  { className: "conv-info" },
                  h("div", { className: "conv-title", title: conv.titulo }, conv.titulo),
                  h(
                    "div",
                    { className: "conv-meta" },
                    `${conv.total_mensagens} msg · #${conv.conversation_id}`
                  )
                ),
                h(
                  "button",
                  {
                    type: "button",
                    className: "conv-delete",
                    title: "Excluir conversa",
                    onClick: (e) => removerConversa(e, conv.conversation_id),
                  },
                  "×"
                )
              )
            )
      ),

      h(
        "div",
        { className: "sidebar-footer" },
        h(
          "button",
          {
            type: "button",
            className: "quality-btn",
            onClick: abrirPainelQualidade,
          },
          "Qualidade do RAG"
        ),
        h(
          "div",
          { className: "sidebar-links" },
          h(
            "a",
            { className: "sidebar-link", href: "/docs", target: "_blank", rel: "noreferrer" },
            "Swagger /docs"
          ),
          h(
            "a",
            {
              className: "sidebar-link",
              href: "/index/status",
              target: "_blank",
              rel: "noreferrer",
            },
            "Status Índice"
          )
        ),
        h("div", { className: "sidebar-stack" }, "RAG · LangGraph · Gemini · ChromaDB · SQLite")
      )
    ),

    /* Área principal */
    h(
      "div",
      { className: "main-area" },
      h(
        "header",
        { className: "topbar" },
        h(
          "div",
          { className: "topbar-title" },
          h("h1", null, conversaAtiva ? conversaAtiva.titulo : "Nova conversa"),
          h(
            "p",
            null,
            "Respostas fundamentadas exclusivamente na política de viagens corporativas"
          )
        ),
        h(
          "div",
          { className: "status-pills" },
          conversaAtivaId &&
            h(
              "button",
              {
                type: "button",
                className: "pill pill-id",
                onClick: copiarConversationId,
                title: "Clique para copiar o conversation_id e consultar no Postman",
              },
              copiado ? "ID copiado!" : `ID: ${conversaAtivaId}`
            ),
          status &&
            h(
              "span",
              {
                className:
                  status.chunks_indexados > 0 ? "pill pill-ok" : "pill pill-warn",
              },
              h("span", {
                className: status.chunks_indexados > 0 ? "dot" : "dot dot-warn",
              }),
              `${status.chunks_indexados}/15 chunks`
            ),
          status &&
            status.chunks_indexados === 0 &&
            h(
              "button",
              {
                type: "button",
                className: "index-btn",
                onClick: indexarBasePelaApi,
                disabled: indexando,
              },
              indexando ? "Indexando..." : "Indexar base"
            ),
          status &&
            h("span", { className: "pill pill-model" }, status.modelo_llm)
        )
      ),

      h(
        "main",
        { className: "chat-scroll" },
        h(
          "div",
          { className: "chat-container" },
          mensagens.length === 0
            ? h(
                "section",
                { className: "welcome" },
                h(
                  "span",
                  { className: "welcome-badge" },
                  "Desafio 2 · Assistente Corporativo RAG"
                ),
                h("h2", null, "Como posso ajudar com sua viagem corporativa?"),
                h(
                  "p",
                  null,
                  "Pergunte sobre limites de alimentação e hospedagem, prazos de prestação de contas, adiantamentos, passagens ou exceções. O assistente consulta os 15 chunks indexados no ChromaDB, aplica reranking, guardrails e cita exatamente as fontes usadas."
                ),
                h(
                  "div",
                  { className: "examples-grid" },
                  EXEMPLOS.map((ex) =>
                    h(
                      "button",
                      {
                        key: ex.texto,
                        type: "button",
                        className: "example-card",
                        onClick: () => enviarPergunta(ex.texto),
                        disabled: carregando,
                      },
                      h("span", { className: "example-tag" }, ex.tag),
                      h("span", { className: "example-text" }, ex.texto)
                    )
                  )
                )
              )
            : mensagens.map((item, idx) => h(Mensagem, { key: item.id || idx, item })),

          carregando &&
            h(
              "div",
              { className: "msg-row" },
              h("div", { className: "avatar avatar-bot" }, "IA"),
              h(
                "div",
                { className: "bubble bubble-bot" },
                h(
                  "div",
                  { className: "typing" },
                  h("span", { className: "dots" }, h("span"), h("span"), h("span")),
                  h("span", null, "Consultando ChromaDB e gerando resposta...")
                )
              )
            ),
          h("div", { ref: fimChatRef })
        )
      ),

      h(
        "footer",
        { className: "composer-wrap" },
        h(
          "form",
          { className: "composer", onSubmit: handleSubmit },
          h(
            "div",
            { className: "controls" },
            h(
              "div",
              { className: "controls-left" },
              h(
                "label",
                null,
                "Top-K:",
                h(
                  "select",
                  {
                    value: topK,
                    onChange: (e) => setTopK(Number(e.target.value)),
                    disabled: carregando,
                  },
                  h("option", { value: 3 }, "3 chunks"),
                  h("option", { value: 5 }, "5 chunks"),
                  h("option", { value: 8 }, "8 chunks")
                )
              ),
              h(
                "label",
                null,
                h("input", {
                  type: "checkbox",
                  checked: usarRerank,
                  onChange: (e) => setUsarRerank(e.target.checked),
                  disabled: carregando,
                }),
                "Reranking ativo (RF04)"
              )
            ),
            h(
              "span",
              { className: "controls-hint" },
              `${pergunta.length}/${MAX_PERGUNTA_CHARS} · Enter para enviar`
            )
          ),
          h(
            "div",
            { className: "input-box" },
            h("input", {
              type: "text",
              maxLength: MAX_PERGUNTA_CHARS,
              placeholder: "Digite sua pergunta sobre a política de viagens e reembolsos...",
              value: pergunta,
              onChange: (e) => setPergunta(e.target.value),
              disabled: carregando,
            }),
            h(
              "button",
              {
                type: "submit",
                className: "send-btn",
                disabled: carregando || !pergunta.trim(),
              },
              carregando ? "Enviando..." : "Enviar"
            )
          )
        )
      )
    ),

    /* Modal de Qualidade do RAG */
    modalQualidade &&
      h(
        "div",
        {
          className: "modal-backdrop",
          onClick: () => setModalQualidade(false),
        },
        h(
          "div",
          {
            className: "modal-card",
            onClick: (e) => e.stopPropagation(),
          },
          h(
            "div",
            { className: "modal-header" },
            h(
              "div",
              null,
              h("h2", null, "Painel de Qualidade do RAG"),
              h("p", null, "Saúde do índice ChromaDB, métricas de busca e avaliação das 9 perguntas")
            ),
            h(
              "button",
              {
                type: "button",
                className: "modal-close",
                onClick: () => setModalQualidade(false),
              },
              "×"
            )
          ),
          carregandoQualidade
            ? h("div", { className: "modal-body" }, "Carregando indicadores...")
            : !dadosQualidade
            ? h("div", { className: "modal-body" }, "Não foi possível carregar os indicadores.")
            : (() => {
                const idx = dadosQualidade.status_indice || {};
                const sc = (dadosQualidade.ultima_avaliacao && dadosQualidade.ultima_avaliacao.scorecard) || null;
                const cfg = (dadosQualidade.ultima_avaliacao && dadosQualidade.ultima_avaliacao.config) || {};
                const perguntas = dadosQualidade.resumo_perguntas || [];
                return h(
                  "div",
                  { className: "modal-body" },
                  h(
                    "div",
                    { className: "kpi-grid" },
                    h(
                      "div",
                      { className: "kpi-card" },
                      h("span", { className: "kpi-label" }, "Índice ChromaDB"),
                      h(
                        "strong",
                        { className: idx.precisa_reindexar ? "kpi-warn" : "kpi-ok" },
                        idx.precisa_reindexar
                          ? `Reindexar (${idx.total_chunks_indexados}/${idx.total_arquivos_chunks})`
                          : `Sincronizado (${idx.total_chunks_indexados}/${idx.total_arquivos_chunks})`
                      )
                    ),
                    sc &&
                      h(
                        "div",
                        { className: "kpi-card" },
                        h("span", { className: "kpi-label" }, `Recall@${cfg.top_k || 5} / Top-1`),
                        h(
                          "strong",
                          { className: "kpi-ok" },
                          `${sc.retrieval.recall_at_k_pct}% / ${sc.retrieval.top1_hit_rate_pct}%`
                        )
                      ),
                    sc &&
                      h(
                        "div",
                        { className: "kpi-card" },
                        h("span", { className: "kpi-label" }, "Redução de ruído"),
                        h("strong", null, `${sc.reranking.reducao_ruido_pct}%`)
                      ),
                    sc &&
                      h(
                        "div",
                        { className: "kpi-card" },
                        h("span", { className: "kpi-label" }, "Fatos / Nota Juiz"),
                        h(
                          "strong",
                          { className: "kpi-ok" },
                          `${sc.respostas.cobertura_fatos_pct}% · ${
                            sc.respostas.nota_geral_media !== null
                              ? sc.respostas.nota_geral_media + "/10"
                              : "-"
                          }`
                        )
                      )
                  ),
                  sc &&
                    h(
                      "div",
                      { className: "diag-box" },
                      h("strong", null, `Status geral: ${sc.status_geral}`),
                      h(
                        "ul",
                        null,
                        (sc.recomendacoes || []).map((rec, i) => h("li", { key: i }, rec))
                      )
                    ),
                  perguntas.length > 0 &&
                    h(
                      "div",
                      { className: "table-wrap" },
                      h(
                        "table",
                        { className: "eval-table" },
                        h(
                          "thead",
                          null,
                          h(
                            "tr",
                            null,
                            h("th", null, "#"),
                            h("th", null, "Cenário"),
                            h("th", null, "Chunks"),
                            h("th", null, "Fatos"),
                            h("th", null, "Juiz"),
                            h("th", null, "Status")
                          )
                        ),
                        h(
                          "tbody",
                          null,
                          perguntas.map((p) =>
                            h(
                              "tr",
                              { key: p.id },
                              h("td", null, p.id),
                              h("td", null, p.tipo),
                              h(
                                "td",
                                null,
                                p.chunks_selecionados.length > 0
                                  ? p.chunks_selecionados.join(", ")
                                  : "Nenhum (RF07)"
                              ),
                              h("td", null, p.fatos_pct !== null ? `${p.fatos_pct}%` : "-"),
                              h("td", null, p.juiz_media !== null ? `${p.juiz_media}/10` : "-"),
                              h(
                                "td",
                                { className: p.status === "OK" ? "st-ok" : "st-warn" },
                                p.status
                              )
                            )
                          )
                        )
                      )
                    )
                );
              })()
        )
      )
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
