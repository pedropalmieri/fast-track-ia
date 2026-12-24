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
  const rerankeados = item.chunksRerankeados || [];

  return h(
    "div",
    { className: classe },
    h("div", null, item.texto),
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
  const [mensagens, setMensagens] = useState([]);
  const [pergunta, setPergunta] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [topK, setTopK] = useState(5);
  const [usarRerank, setUsarRerank] = useState(true);
  const [status, setStatus] = useState(null);
  const fimChatRef = useRef(null);

  useEffect(() => {
    fetch("/health")
      .then((res) => res.json())
      .then((dados) => setStatus(dados))
      .catch(() => setStatus(null));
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
    setMensagens((prev) => [...prev, { autor: "usuario", texto }]);
    setCarregando(true);

    try {
      const resp = await fetch("/ask", {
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
          texto: dados.resposta,
          fontes: dados.fontes,
          chunksRerankeados: dados.chunks_rerankeados,
        },
      ]);
    } catch (erro) {
      setMensagens((prev) => [
        ...prev,
        { autor: "assistente", texto: `Erro: ${erro.message}`, erro: true },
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
        status &&
          h(
            "span",
            {
              className:
                status.chunks_indexados > 0 ? "badge" : "badge badge-warn",
            },
            `${status.chunks_indexados} chunks · ${status.modelo_llm}`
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
            "Faça uma pergunta sobre limites de despesas, prazos, adiantamento ou exceções de viagem, ou clique em um dos exemplos acima."
          )
        : mensagens.map((item, idx) => h(Mensagem, { key: idx, item })),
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
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
