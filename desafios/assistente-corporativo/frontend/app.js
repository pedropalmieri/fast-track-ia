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

function Mensagem({ item, ehUltima, onSugestao, desabilitado }) {
  const ehUsuario = item.autor === "usuario";
  const fontes = item.fontes || [];
  const rerankeados = item.chunks_rerankeados || [];
  const sugestoes = ehUltima && !ehUsuario ? item.sugestoes || [] : [];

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
      (fontes.length > 0 || rerankeados.length > 0 || sugestoes.length > 0 || item.requestId) &&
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
                  const simPct = Math.max(0, Math.min(100, Number((c.similaridade * 100).toFixed(1))));
                  const temNota = c.nota_rerank !== null && c.nota_rerank !== undefined;
                  const notaPct = temNota ? Math.max(0, Math.min(100, c.nota_rerank * 10)) : 0;
                  const aprovado = fontes.includes(c.chunk_id);
                  return h(
                    "li",
                    {
                      key: c.chunk_id,
                      className: aprovado ? "chunk-card chunk-card-ok" : "chunk-card chunk-card-off",
                    },
                    h(
                      "div",
                      { className: "chunk-card-head" },
                      h("span", { className: "chunk-score" }, `Chunk ${c.chunk_id} · ${c.titulo}`),
                      h(
                        "span",
                        { className: aprovado ? "badge-ok" : "badge-drop" },
                        aprovado ? "Aprovado" : "Descartado"
                      )
                    ),
                    h(
                      "div",
                      { className: "mini-bars" },
                      h(
                        "div",
                        { className: "mini-bar-row" },
                        h("span", { className: "mini-bar-label" }, "Vetorial"),
                        h(
                          "div",
                          { className: "bar-track" },
                          h("div", { className: "bar-fill bar-vec", style: { width: `${simPct}%` } })
                        ),
                        h("span", { className: "mini-bar-val" }, `${simPct}%`)
                      ),
                      temNota &&
                        h(
                          "div",
                          { className: "mini-bar-row" },
                          h("span", { className: "mini-bar-label" }, "Rerank"),
                          h(
                            "div",
                            { className: "bar-track" },
                            h("div", {
                              className: aprovado ? "bar-fill bar-ok" : "bar-fill bar-drop",
                              style: { width: `${notaPct}%` },
                            })
                          ),
                          h("span", { className: "mini-bar-val" }, `${c.nota_rerank.toFixed(1)}/10`)
                        )
                    ),
                    c.motivo_rerank &&
                      h("div", { className: "chunk-reason" }, c.motivo_rerank)
                  );
                })
              )
            ),
          sugestoes.length > 0 &&
            h(
              "div",
              { className: "followup-box" },
              h("span", { className: "followup-label" }, "Quer continuar por aqui?"),
              h(
                "div",
                { className: "followup-chips" },
                sugestoes.map((sug) =>
                  h(
                    "button",
                    {
                      key: sug,
                      type: "button",
                      className: "followup-chip",
                      onClick: () => onSugestao && onSugestao(sug),
                      disabled: desabilitado,
                    },
                    sug
                  )
                )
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
  const [abaModal, setAbaModal] = useState("scorecard");
  const [dadosQualidade, setDadosQualidade] = useState(null);
  const [carregandoQualidade, setCarregandoQualidade] = useState(false);
  const [raioXAtivo, setRaioXAtivo] = useState(null);
  const [perguntaRaioX, setPerguntaRaioX] = useState("");
  const [topKRaioX, setTopKRaioX] = useState(5);
  const [notaMinRaioX, setNotaMinRaioX] = useState(3.0);
  const [rerankRaioX, setRerankRaioX] = useState(true);
  const [simulandoRaioX, setSimulandoRaioX] = useState(false);
  const [erroRaioX, setErroRaioX] = useState("");
  const fimChatRef = useRef(null);

  function selecionarPerguntaRaioX(p) {
    if (!p || !p.raio_x) return;
    setRaioXAtivo({
      origem: `Evidência oficial · Pergunta #${p.id} (${p.tipo})`,
      pergunta: p.pergunta,
      chunks_esperados: p.chunks_esperados || [],
      ...p.raio_x,
    });
    setPerguntaRaioX(p.pergunta);
    setErroRaioX("");
    setAbaModal("raiox");
  }

  async function abrirPainelQualidade(abaInicial = "scorecard") {
    setModalQualidade(true);
    setAbaModal(abaInicial);
    setCarregandoQualidade(true);
    try {
      const { dados } = await apiFetch("/evaluation/latest");
      setDadosQualidade(dados);
      const lista = (dados && dados.resumo_perguntas) || [];
      if (lista.length > 0 && !raioXAtivo) {
        const primeira = lista[0];
        if (primeira.raio_x) {
          setRaioXAtivo({
            origem: `Evidência oficial · Pergunta #${primeira.id} (${primeira.tipo})`,
            pergunta: primeira.pergunta,
            chunks_esperados: primeira.chunks_esperados || [],
            ...primeira.raio_x,
          });
          setPerguntaRaioX(primeira.pergunta);
        }
      }
    } catch {
      setDadosQualidade(null);
    } finally {
      setCarregandoQualidade(false);
    }
  }

  async function simularBuscaVetorial(event) {
    if (event) event.preventDefault();
    const texto = perguntaRaioX.trim();
    if (!texto || simulandoRaioX) return;
    setSimulandoRaioX(true);
    setErroRaioX("");
    try {
      const { dados, requestId, duracaoMs } = await apiFetch("/debug/retrieval", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pergunta: texto,
          top_k: Number(topKRaioX),
          top_n: 3,
          nota_minima: Number(notaMinRaioX),
          usar_rerank: rerankRaioX,
        }),
      });
      setRaioXAtivo({
        origem: `Simulação ao vivo · req ${requestId} (${duracaoMs} ms)`,
        pergunta: dados.pergunta,
        chunks_esperados: [],
        etapa_1_busca_vetorial: dados.etapa_1_busca_vetorial,
        etapa_2_reranking: dados.etapa_2_reranking,
        resumo_filtro: dados.resumo_filtro,
      });
    } catch (erro) {
      setErroRaioX(erro.message);
    } finally {
      setSimulandoRaioX(false);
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
          sugestoes: dados.sugestoes || [],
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
            onClick: () => abrirPainelQualidade("scorecard"),
          },
          "Qualidade e Busca Vetorial"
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
            : mensagens.map((item, idx) =>
                h(Mensagem, {
                  key: item.id || idx,
                  item,
                  ehUltima: idx === mensagens.length - 1,
                  onSugestao: enviarPergunta,
                  desabilitado: carregando,
                })
              ),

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

    /* Modal de Qualidade e Raio-X da Busca Vetorial */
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
            className: "modal-card modal-card-wide",
            onClick: (e) => e.stopPropagation(),
          },
          h(
            "div",
            { className: "modal-header" },
            h(
              "div",
              null,
              h("h2", null, "Qualidade do RAG & Raio-X da Busca Vetorial"),
              h(
                "p",
                null,
                "Visualize o scorecard geral, compare busca vetorial vs. reranking e teste perguntas ao vivo"
              )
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
          h(
            "div",
            { className: "modal-tabs" },
            h(
              "button",
              {
                type: "button",
                className: abaModal === "scorecard" ? "tab-btn tab-btn-active" : "tab-btn",
                onClick: () => setAbaModal("scorecard"),
              },
              "1. Scorecard & 9 Perguntas"
            ),
            h(
              "button",
              {
                type: "button",
                className: abaModal === "raiox" ? "tab-btn tab-btn-active" : "tab-btn",
                onClick: () => setAbaModal("raiox"),
              },
              "2. Raio-X da Busca Vetorial & Ranking"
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

                if (abaModal === "raiox") {
                  const rx = raioXAtivo;
                  const resumo = (rx && rx.resumo_filtro) || null;
                  const etapa1 = (rx && rx.etapa_1_busca_vetorial) || [];
                  const etapa2 = (rx && rx.etapa_2_reranking) || [];
                  return h(
                    "div",
                    { className: "modal-body" },
                    h(
                      "form",
                      { className: "sim-box", onSubmit: simularBuscaVetorial },
                      h(
                        "div",
                        { className: "sim-row" },
                        h("input", {
                          type: "text",
                          className: "sim-input",
                          maxLength: MAX_PERGUNTA_CHARS,
                          placeholder: "Digite qualquer pergunta para ver a busca vetorial e o reranking ao vivo...",
                          value: perguntaRaioX,
                          onChange: (e) => setPerguntaRaioX(e.target.value),
                          disabled: simulandoRaioX,
                        }),
                        h(
                          "button",
                          {
                            type: "submit",
                            className: "sim-btn",
                            disabled: simulandoRaioX || !perguntaRaioX.trim(),
                          },
                          simulandoRaioX ? "Simulando..." : "Simular busca"
                        )
                      ),
                      h(
                        "div",
                        { className: "sim-controls" },
                        h(
                          "label",
                          null,
                          "Top-K (ChromaDB): ",
                          h(
                            "select",
                            {
                              value: topKRaioX,
                              onChange: (e) => setTopKRaioX(Number(e.target.value)),
                            },
                            h("option", { value: 3 }, "3"),
                            h("option", { value: 5 }, "5"),
                            h("option", { value: 8 }, "8"),
                            h("option", { value: 10 }, "10")
                          )
                        ),
                        h(
                          "label",
                          null,
                          "Nota de corte: ",
                          h(
                            "select",
                            {
                              value: notaMinRaioX,
                              onChange: (e) => setNotaMinRaioX(Number(e.target.value)),
                            },
                            h("option", { value: 2.0 }, "2.0 / 10"),
                            h("option", { value: 3.0 }, "3.0 / 10 (padrão)"),
                            h("option", { value: 5.0 }, "5.0 / 10"),
                            h("option", { value: 7.0 }, "7.0 / 10")
                          )
                        ),
                        h(
                          "label",
                          null,
                          h("input", {
                            type: "checkbox",
                            checked: rerankRaioX,
                            onChange: (e) => setRerankRaioX(e.target.checked),
                          }),
                          " Aplicar Reranking (RF04)"
                        )
                      ),
                      perguntas.length > 0 &&
                        h(
                          "div",
                          { className: "preset-row" },
                          h("span", { className: "preset-label" }, "Inspecionar perguntas oficiais:"),
                          perguntas.map((p) =>
                            h(
                              "button",
                              {
                                key: p.id,
                                type: "button",
                                className:
                                  rx && rx.pergunta === p.pergunta
                                    ? "preset-chip preset-chip-active"
                                    : "preset-chip",
                                onClick: () => selecionarPerguntaRaioX(p),
                                title: p.pergunta,
                              },
                              `P${p.id} · ${p.tipo.split(" ")[0]}`
                            )
                          )
                        )
                    ),
                    erroRaioX && h("div", { className: "sim-error" }, `Erro na simulação: ${erroRaioX}`),
                    rx &&
                      resumo &&
                      h(
                        "div",
                        { className: "raiox-wrap" },
                        h(
                          "div",
                          { className: "raiox-meta" },
                          h("strong", null, rx.pergunta),
                          h("span", null, rx.origem)
                        ),
                        h(
                          "div",
                          { className: "funnel-grid" },
                          h(
                            "div",
                            { className: "funnel-step" },
                            h("span", { className: "funnel-tag" }, "Etapa 1 · ChromaDB"),
                            h("strong", null, `${resumo.total_recuperados} chunks recuperados`),
                            h("small", null, "Ordenados por similaridade de cosseno")
                          ),
                          h("div", { className: "funnel-arrow" }, "→"),
                          h(
                            "div",
                            { className: "funnel-step" },
                            h("span", { className: "funnel-tag" }, "Etapa 2 · Reranker Gemini"),
                            h(
                              "strong",
                              null,
                              resumo.usar_rerank
                                ? `Corte >= ${resumo.nota_minima.toFixed(1)}/10`
                                : "Reranking desligado"
                            ),
                            h("small", null, `${resumo.total_descartados} descartados (${resumo.reducao_ruido_pct}% menos ruído)`)
                          ),
                          h("div", { className: "funnel-arrow" }, "→"),
                          h(
                            "div",
                            {
                              className: resumo.dispararia_rf07
                                ? "funnel-step funnel-step-warn"
                                : "funnel-step funnel-step-ok",
                            },
                            h("span", { className: "funnel-tag" }, "Etapa 3 · Contexto final"),
                            h(
                              "strong",
                              null,
                              resumo.dispararia_rf07
                                ? "0 aprovados → RF07"
                                : `${resumo.total_aprovados} chunks aprovados`
                            ),
                            h(
                              "small",
                              null,
                              resumo.dispararia_rf07
                                ? "Sem contexto suficiente (evita alucinação)"
                                : "Enviados ao prompt de geração"
                            )
                          )
                        ),
                        h(
                          "div",
                          { className: "rank-columns" },
                          h(
                            "div",
                            { className: "rank-col" },
                            h("h3", null, "Antes: Busca Vetorial (ChromaDB)"),
                            etapa1.map((c) =>
                              h(
                                "div",
                                { key: c.chunk_id, className: "rank-item" },
                                h(
                                  "div",
                                  { className: "rank-item-top" },
                                  h("span", { className: "rank-pos" }, `#${c.posicao_vetorial}`),
                                  h("strong", null, `Chunk ${c.chunk_id} · ${c.titulo}`),
                                  h("span", { className: "rank-val-vec" }, `${c.similaridade_pct}%`)
                                ),
                                h(
                                  "div",
                                  { className: "bar-track bar-track-lg" },
                                  h("div", {
                                    className: "bar-fill bar-vec",
                                    style: { width: `${Math.max(2, Math.min(100, c.similaridade_pct))}%` },
                                  })
                                ),
                                h(
                                  "div",
                                  { className: "rank-sub" },
                                  `distância cosseno: ${c.distancia_cosseno} · ${c.trecho}`
                                )
                              )
                            )
                          ),
                          h(
                            "div",
                            { className: "rank-col" },
                            h("h3", null, "Depois: Ranking Final (Pós-Rerank)"),
                            etapa2.map((c) => {
                              const notaPct =
                                c.nota_rerank !== null && c.nota_rerank !== undefined
                                  ? Math.max(2, Math.min(100, c.nota_rerank * 10))
                                  : Math.max(2, Math.min(100, c.similaridade_pct));
                              const shiftText =
                                c.variacao_posicao > 0
                                  ? `↑ +${c.variacao_posicao}`
                                  : c.variacao_posicao < 0
                                  ? `↓ ${c.variacao_posicao}`
                                  : "=";
                              const shiftClass =
                                c.variacao_posicao > 0
                                  ? "shift-up"
                                  : c.variacao_posicao < 0
                                  ? "shift-down"
                                  : "shift-eq";
                              return h(
                                "div",
                                {
                                  key: c.chunk_id,
                                  className: c.aprovado
                                    ? "rank-item rank-item-ok"
                                    : "rank-item rank-item-drop",
                                },
                                h(
                                  "div",
                                  { className: "rank-item-top" },
                                  h("span", { className: "rank-pos" }, `#${c.posicao_rerank}`),
                                  h("span", { className: `shift-badge ${shiftClass}` }, shiftText),
                                  h("strong", null, `Chunk ${c.chunk_id} · ${c.titulo}`),
                                  h(
                                    "span",
                                    { className: c.aprovado ? "badge-ok" : "badge-drop" },
                                    c.aprovado ? "APROVADO" : "DESCARTADO"
                                  )
                                ),
                                h(
                                  "div",
                                  { className: "bar-track bar-track-lg" },
                                  h("div", {
                                    className: c.aprovado ? "bar-fill bar-ok" : "bar-fill bar-drop",
                                    style: { width: `${notaPct}%` },
                                  })
                                ),
                                h(
                                  "div",
                                  { className: "rank-sub" },
                                  c.nota_rerank !== null && c.nota_rerank !== undefined
                                    ? `Nota ${c.nota_rerank.toFixed(1)}/10 (era #${c.posicao_vetorial} · ${c.similaridade_pct}%) — ${c.motivo_rerank || c.status_corte}`
                                    : `Vetorial ${c.similaridade_pct}% — ${c.status_corte}`
                                )
                              );
                            })
                          )
                        )
                      )
                  );
                }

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
                            h("th", null, "Status"),
                            h("th", null, "Ranking")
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
                              ),
                              h(
                                "td",
                                null,
                                h(
                                  "button",
                                  {
                                    type: "button",
                                    className: "inspect-btn",
                                    onClick: () => selecionarPerguntaRaioX(p),
                                  },
                                  "Ver ranking"
                                )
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
