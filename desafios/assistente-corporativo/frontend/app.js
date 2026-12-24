const { useState, useEffect, useRef } = React;
const h = React.createElement;

const EXEMPLOS = [
  "Qual é o limite diário de reembolso para despesas com alimentação?",
  "Quais são os limites financeiros para hospedagem e alimentação?",
  "Vou gastar R$ 4.000,00. Qual o valor máximo de adiantamento?",
  "Posso levar um acompanhante durante a viagem corporativa?",
];

function Mensagem({ item }) {
  const classe =
    item.autor === "usuario"
      ? "msg msg-user"
      : item.erro
      ? "msg msg-bot msg-error"
      : "msg msg-bot";

  const fontes = item.fontes || [];
  const rerankeados = item.chunks_rerankeados || [];

  return h(
    "div",
    { className: classe },
    h("div", null, item.conteudo),
    fontes.length > 0 &&
      h(
        "div",
        { className: "sources" },
        fontes.map((id) =>
          h("span", { key: id, className: "source-tag" }, `Chunk ${id}`)
        )
      ),
    rerankeados.length > 0 &&
      h(
        "details",
        { className: "details" },
        h("summary", null, `Ver chunks avaliados (${rerankeados.length})`),
        h(
          "ul",
          { className: "chunk-list" },
          rerankeados.map((c) => {
            const nota =
              c.nota_rerank !== null && c.nota_rerank !== undefined
                ? ` | nota ${c.nota_rerank.toFixed(1)}/10`
                : "";
            return h(
              "li",
              { key: c.chunk_id },
              `Chunk ${c.chunk_id} (${c.titulo}) — sim. ${c.similaridade.toFixed(2)}${nota}`
            );
          })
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
  const fimChatRef = useRef(null);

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
      // Mantém estado atual caso a API ainda esteja iniciando.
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
      // Se ainda não existe conversa ativa, cria uma automaticamente antes de enviar.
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

      // Atualiza lista lateral com o novo título e contador de mensagens.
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
    h(
      "aside",
      { className: "sidebar" },
      h(
        "div",
        { className: "sidebar-top" },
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
          { className: "sidebar-user" },
          `Sessão: ${status ? status.usuario_padrao : "pedropalmieri"}`
        )
      ),
      h(
        "div",
        { className: "conv-list" },
        conversas.length === 0
          ? h(
              "div",
              { className: "conv-empty" },
              "Nenhuma conversa salva ainda. Envie uma pergunta ou clique em + Nova conversa."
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
                    `${conv.total_mensagens} msg · ${conv.conversation_id}`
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
      )
    ),

    h(
      "div",
      { className: "app" },
      h(
        "header",
        { className: "header" },
        h(
          "div",
          null,
          h("h1", null, "Assistente Corporativo"),
          h("p", null, "Política de Viagens Corporativas e Reembolsos (RAG + LangGraph)")
        ),
        h(
          "div",
          { className: "status-box" },
          conversaAtivaId &&
            h(
              "span",
              { className: "badge badge-id", title: "conversation_id ativo" },
              `ID: ${conversaAtivaId}`
            ),
          status &&
            h(
              "span",
              {
                className:
                  status.chunks_indexados > 0 ? "badge" : "badge badge-warn",
              },
              `${status.chunks_indexados} chunks · ${status.modelo_llm}`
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
          h(
            "a",
            { className: "docs-link", href: "/docs", target: "_blank", rel: "noreferrer" },
            "API Docs"
          )
        )
      ),

      h(
        "div",
        { className: "suggestions" },
        EXEMPLOS.map((ex) =>
          h(
            "button",
            {
              key: ex,
              type: "button",
              className: "suggestion-btn",
              onClick: () => enviarPergunta(ex),
              disabled: carregando,
            },
            ex
          )
        )
      ),

      h(
        "main",
        { className: "chat-box" },
        mensagens.length === 0
          ? h(
              "div",
              { className: "empty-state" },
              "Faça uma pergunta sobre limites de despesas, prazos, adiantamento ou exceções de viagem. Cada conversa fica salva com seu próprio conversation_id no SQLite."
            )
          : mensagens.map((item, idx) => h(Mensagem, { key: item.id || idx, item })),
        carregando &&
          h("div", { className: "msg msg-bot" }, "Consultando a política..."),
        h("div", { ref: fimChatRef })
      ),

      h(
        "form",
        { className: "composer", onSubmit: handleSubmit },
        h(
          "div",
          { className: "controls" },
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
              h("option", { value: 3 }, "3"),
              h("option", { value: 5 }, "5"),
              h("option", { value: 8 }, "8")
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
            "Usar reranking"
          )
        ),
        h(
          "div",
          { className: "input-row" },
          h("input", {
            type: "text",
            placeholder: "Digite sua dúvida sobre a política de viagens...",
            value: pergunta,
            onChange: (e) => setPergunta(e.target.value),
            disabled: carregando,
          }),
          h(
            "button",
            { type: "submit", disabled: carregando || !pergunta.trim() },
            carregando ? "Enviando..." : "Enviar"
          )
        )
      )
    )
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
