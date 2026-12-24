const { useState, useEffect, useRef } = React;
const h = React.createElement;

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
      h("div", null, renderTextoFormatado(item.conteudo)),
      (fontes.length > 0 || rerankeados.length > 0) &&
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
  const fimChatRef = useRef(null);

  const conversaAtiva = conversas.find((c) => c.conversation_id === conversaAtivaId);

  async function carregarStatus() {
    try {
      const res = await fetch("/health");
      if (res.ok) setStatus(await res.json());
    } catch {
      setStatus(null);
    }
  }

  async function indexarBasePelaApi() {
    if (indexando) return;
    setIndexando(true);
    try {
      const res = await fetch("/index", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true }),
      });
      if (res.ok) {
        await carregarStatus();
      }
    } finally {
      setIndexando(false);
    }
  }

  async function carregarConversas(selecionarPrimeira = false) {
    try {
      const res = await fetch("/conversations");
      if (!res.ok) return;
      const dados = await res.json();
      setConversas(dados.conversas || []);

      if (selecionarPrimeira && dados.conversas && dados.conversas.length > 0) {
        abrirConversa(dados.conversas[0].conversation_id);
      }
    } catch {
      // Aguarda API ficar disponível.
    }
  }

  async function abrirConversa(conversationId) {
    setConversaAtivaId(conversationId);
    try {
      const res = await fetch(`/conversations/${conversationId}`);
      if (!res.ok) return;
      const dados = await res.json();
      setMensagens(dados.mensagens || []);
    } catch {
      setMensagens([]);
    }
  }

  async function criarNovaConversa() {
    const res = await fetch("/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    if (!res.ok) return null;

    const nova = await res.json();
    setConversas((prev) => [nova, ...prev]);
    setConversaAtivaId(nova.conversation_id);
    setMensagens([]);
    return nova.conversation_id;
  }

  async function removerConversa(event, conversationId) {
    event.stopPropagation();
    const res = await fetch(`/conversations/${conversationId}`, {
      method: "DELETE",
    });
    if (!res.ok) return;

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
      setTimeout(() => setCopiado(false), 1500);
    });
  }

  useEffect(() => {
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

    setPergunta("");
    setCarregando(true);

    try {
      let idAtual = conversaAtivaId;
      if (!idAtual) {
        idAtual = await criarNovaConversa();
        if (!idAtual) throw new Error("Não foi possível criar uma nova conversa.");
      }

      setMensagens((prev) => [...prev, { autor: "usuario", conteudo: texto }]);

      const resp = await fetch(`/conversations/${idAtual}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pergunta: texto,
          top_k: Number(topK),
          usar_rerank: usarRerank,
        }),
      });

      const dados = await resp.json();
      if (!resp.ok) {
        throw new Error(dados.detail || "Erro ao consultar a API.");
      }

      setMensagens((prev) => [
        ...prev,
        {
          autor: "assistente",
          conteudo: dados.resposta,
          fontes: dados.fontes,
          chunks_rerankeados: dados.chunks_rerankeados,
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
        h("div", { className: "sidebar-stack" }, "RAG · LangGraph · Gemini · ChromaDB")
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
                  "Pergunte sobre limites de alimentação e hospedagem, prazos de prestação de contas, adiantamentos, passagens ou exceções. O assistente consulta os 15 chunks indexados no ChromaDB, aplica reranking e cita exatamente as fontes usadas."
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
            h("span", { className: "controls-hint" }, "Pressione Enter para enviar")
          ),
          h(
            "div",
            { className: "input-box" },
            h("input", {
              type: "text",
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
    )
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
