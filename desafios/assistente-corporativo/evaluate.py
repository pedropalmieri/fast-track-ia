import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent
if str(PASTA_PROJETO) not in sys.path:
    sys.path.insert(0, str(PASTA_PROJETO))

from src.config import carregar_config
from src.graph import consultar_assistente
from src.indexing import abrir_colecao_chroma, indexar_chunks, inspecionar_indice
from src.quality import (
    avaliar_resposta_juiz,
    calcular_scorecard_rag,
    verificar_fatos_resposta,
)

# As 9 perguntas de avaliação fornecidas no enunciado do desafio,
# acompanhadas dos fatos obrigatórios usados na verificação objetiva de qualidade.
PERGUNTAS_TESTE = [
    {
        "id": 1,
        "tipo": "Pergunta direta",
        "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
        "chunks_esperados": ["006"],
        "fatos_esperados": ["120,00", "café da manhã", "almoço", "jantar", ["bebidas alcoólicas", "álcool"]],
        "resposta_esperada": (
            "O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem, "
            "contemplando café da manhã, almoço e jantar. Bebidas alcoólicas não são reembolsáveis."
        ),
    },
    {
        "id": 2,
        "tipo": "Combinação de informações",
        "pergunta": "Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?",
        "chunks_esperados": ["010"],
        "fatos_esperados": ["5 dias úteis", "segunda-feira"],
        "resposta_esperada": (
            "A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno. "
            "Retornando na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte."
        ),
    },
    {
        "id": 3,
        "tipo": "Múltiplos chunks",
        "pergunta": "Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?",
        "chunks_esperados": ["005", "006"],
        "fatos_esperados": ["350,00", "120,00", "diretoria", ["bebidas alcoólicas", "álcool"]],
        "resposta_esperada": (
            "Hospedagem: R$ 350,00 por diária (incluindo taxas obrigatórias; acima disso exige autorização prévia da diretoria). "
            "Alimentação: R$ 120,00 por dia de viagem (café da manhã, almoço e jantar; sem bebidas alcoólicas)."
        ),
    },
    {
        "id": 4,
        "tipo": "Interpretação de regras",
        "pergunta": "Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?",
        "chunks_esperados": ["004"],
        "fatos_esperados": [["não é permitida", "não"], "diretoria", "econômica"],
        "resposta_esperada": (
            "As passagens devem ser compradas preferencialmente na classe econômica. "
            "Classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. "
            "A duração do voo, sozinha, não libera a compra."
        ),
    },
    {
        "id": 5,
        "tipo": "Combinação de informações e cálculo",
        "pergunta": "Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?",
        "chunks_esperados": ["012"],
        "fatos_esperados": ["70%", "2.800,00", "gestor imediato"],
        "resposta_esperada": (
            "O adiantamento não pode ultrapassar 70% da estimativa total das despesas autorizadas: "
            "R$ 4.000,00 × 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato."
        ),
    },
    {
        "id": 6,
        "tipo": "Informações relacionadas",
        "pergunta": "Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?",
        "chunks_esperados": ["013"],
        "fatos_esperados": ["600,00", "5 dias úteis", "transferência"],
        "resposta_esperada": (
            "Devolver à empresa a diferença de R$ 600,00 em até 5 dias úteis após o retorno da viagem, "
            "por transferência para a conta indicada pelo setor financeiro."
        ),
    },
    {
        "id": 7,
        "tipo": "Fora da base documental",
        "pergunta": "A empresa permite que o colaborador leve um acompanhante durante a viagem corporativa?",
        "chunks_esperados": [],
        "fatos_esperados": [["não contém", "não traz", "não informa", "não encontrei"]],
        "resposta_esperada": (
            "A documentação disponibilizada não informa se é permitido levar acompanhantes. "
            "O assistente não deve inventar uma regra nem usar conhecimento externo."
        ),
    },
    {
        "id": 8,
        "tipo": "Identificação de exceção",
        "pergunta": "Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?",
        "chunks_esperados": ["014"],
        "fatos_esperados": [["sim", "dispensada"], "justificada", "gestor imediato"],
        "resposta_esperada": (
            "Sim. Em situações excepcionais que exijam deslocamento imediato, a antecedência mínima de 7 dias "
            "pode ser dispensada, desde que haja justificativa formal e aprovação do gestor imediato. "
            "As demais regras de prestação de contas e comprovação continuam valendo."
        ),
    },
    {
        "id": 9,
        "tipo": "Prazos de processamento",
        "pergunta": "Depois que eu enviar minha prestação de contas, quanto tempo a empresa tem para analisar e realizar o pagamento?",
        "chunks_esperados": ["011"],
        "fatos_esperados": ["10 dias úteis", "5 dias úteis"],
        "resposta_esperada": (
            "O setor financeiro tem até 10 dias úteis após o recebimento da prestação completa para analisar "
            "e até 5 dias úteis após a aprovação para pagar (máximo de até 15 dias úteis)."
        ),
    },
]


def avaliar_resultado_caso(caso, chunks_recuperados, chunks_selecionados, resposta):
    """Confere se os chunks esperados apareceram na busca e na seleção final."""
    esperados = set(caso["chunks_esperados"])
    ids_recuperados = {c["chunk_id"] for c in chunks_recuperados}
    ids_selecionados = {c["chunk_id"] for c in chunks_selecionados}

    if esperados:
        return esperados.issubset(ids_recuperados), esperados.issubset(ids_selecionados)

    texto_min = resposta.lower()
    avisou_ausencia = any(
        expressao in texto_min
        for expressao in (
            "não contém",
            "nao contem",
            "não traz",
            "nao traz",
            "não informa",
            "nao informa",
            "não encontrei",
            "nao encontrei",
            "não possui",
            "nao possui",
            "não consta",
            "nao consta",
        )
    )
    return True, (len(ids_selecionados) == 0 or avisou_ausencia)


def gerar_relatorio_markdown(resultados, info_execucao, scorecard=None, status_indice=None):
    """Monta o relatório em Markdown com o scorecard de qualidade e os detalhes das 9 perguntas."""
    if scorecard is None:
        scorecard = calcular_scorecard_rag(resultados, status_indice)

    ret = scorecard["retrieval"]
    rr = scorecard["reranking"]
    resp_m = scorecard["respostas"]

    linhas = [
        "# Evidências de Testes e Qualidade do RAG - Assistente Corporativo",
        "",
        f"- **Data da execução:** `{info_execucao['executado_em']}`",
        f"- **Status geral do RAG:** **{scorecard['status_geral']}**",
        f"- **Modelo LLM:** `{info_execucao['llm_model']}`",
        f"- **Modelo de embedding:** `{info_execucao['embedding_model']}`",
        f"- **Banco vetorial:** ChromaDB (`{info_execucao['collection_name']}`)",
        f"- **Top-K:** `{info_execucao['top_k']}` | **Reranking:** `{'ligado' if info_execucao['usar_rerank'] else 'desligado'}` (Top-N: `{info_execucao['top_n']}`)",
        "",
        "## Scorecard de Qualidade do RAG",
        "",
        "| Dimensão | Indicador | Valor |",
        "|---|---|---:|",
        f"| **Busca vetorial (Retrieval)** | Recall@{info_execucao['top_k']} (chunks esperados no Top-K) | **{ret['recall_at_k_pct']}%** ({ret['acertos_recall']}/{scorecard['total_perguntas']}) |",
        f"| **Busca vetorial (Retrieval)** | Top-1 Hit Rate (chunk certo em 1º lugar) | **{ret['top1_hit_rate_pct']}%** ({ret['acertos_top1']}/{ret['total_com_chunk_esperado']}) |",
        f"| **Reranking (RF04)** | Acerto após reranking e filtro | **{rr['acerto_pos_rerank_pct']}%** |",
        f"| **Reranking (RF04)** | Redução de ruído (chunks descartados) | **{rr['reducao_ruido_pct']}%** ({rr['chunks_recuperados_total']} → {rr['chunks_selecionados_total']}) |",
        f"| **Segurança (RF07)** | Proteção fora da base documental | **{rr['protecao_fora_base_pct']}%** |",
    ]

    if resp_m["cobertura_fatos_pct"] is not None:
        linhas.append(f"| **Respostas (Checklist)** | Cobertura média de fatos obrigatórios | **{resp_m['cobertura_fatos_pct']}%** |")
    if resp_m["nota_geral_media"] is not None:
        linhas.extend([
            f"| **Respostas (Juiz LLM)** | Fidelidade ao contexto (anti-alucinação) | **{resp_m['fidelidade_media']}/10** |",
            f"| **Respostas (Juiz LLM)** | Coerência com a pergunta | **{resp_m['coerencia_media']}/10** |",
            f"| **Respostas (Juiz LLM)** | Completude frente à referência | **{resp_m['completude_media']}/10** |",
            f"| **Respostas (Juiz LLM)** | Nota geral média | **{resp_m['nota_geral_media']}/10** |",
        ])

    if status_indice:
        estado_idx = "Sincronizado" if status_indice.get("sincronizado") else "Precisa reindexar"
        linhas.append(
            f"| **Índice ChromaDB** | Integridade ({status_indice.get('total_chunks_indexados')}/{status_indice.get('total_arquivos_chunks')} chunks) | **{estado_idx}** |"
        )

    linhas.extend(["", "### Diagnóstico e recomendações", ""])
    for rec in scorecard["recomendacoes"]:
        linhas.append(f"- {rec}")

    linhas.extend([
        "",
        "## Resumo por pergunta",
        "",
        "| # | Tipo | Esperado | Recuperados (Top-K) | Selecionados | Fatos | Nota Juiz | Status |",
        "|---:|---|---|---|---|---:|---:|---|",
    ])

    for r in resultados:
        esperado = ", ".join(r["chunks_esperados"]) if r["chunks_esperados"] else "Nenhum (fora da base)"
        recuperados = ", ".join(c["chunk_id"] for c in r["chunks_recuperados"])
        selecionados = ", ".join(c["chunk_id"] for c in r["chunks_selecionados"]) or "Nenhum"
        fatos_str = f"{r['fatos']['taxa_pct']}%" if r.get("fatos") else "-"
        juiz_str = f"{r['juiz']['media']:.1f}/10" if r.get("juiz") else "-"
        status = "OK" if r["selecao_ok"] else "Revisar"
        linhas.append(
            f"| {r['id']} | {r['tipo']} | {esperado} | {recuperados} | {selecionados} | {fatos_str} | {juiz_str} | {status} |"
        )

    linhas.extend(["", "## Detalhes por pergunta", ""])

    for r in resultados:
        esperado = ", ".join(r["chunks_esperados"]) if r["chunks_esperados"] else "Nenhum (fora da base)"
        linhas.extend([
            f"### Pergunta {r['id']} - {r['tipo']}",
            "",
            f"**Pergunta:** {r['pergunta']}",
            "",
            f"**Chunks esperados:** {esperado}",
            "",
            "| Ordem | Chunk | Título | Similaridade | Nota Rerank | Motivo |",
            "|---:|---|---|---:|---:|---|",
        ])

        notas_por_id = {c["chunk_id"]: c for c in r["chunks_rerankeados"]}
        for idx, c in enumerate(r["chunks_recuperados"], start=1):
            rr_item = notas_por_id.get(c["chunk_id"], c)
            nota = f"{rr_item['nota_rerank']:.1f}/10" if rr_item.get("nota_rerank") is not None else "-"
            motivo = (rr_item.get("motivo_rerank") or "-").replace("|", "/")
            linhas.append(
                f"| {idx} | `{c['chunk_id']}` | {c['titulo']} | {c['similaridade']:.4f} | {nota} | {motivo} |"
            )

        selecionados = [c["chunk_id"] for c in r["chunks_selecionados"]]
        linhas.extend([
            "",
            f"**Chunks enviados ao LLM:** {', '.join(selecionados) if selecionados else 'Nenhum'}",
            "",
            "**Resposta gerada:**",
            "",
            f"> {r['resposta_gerada'].replace(chr(10), chr(10) + '> ')}",
            "",
            "**Referência esperada (enunciado):**",
            "",
            r["resposta_esperada"],
        ])

        if r.get("fatos"):
            falt = ", ".join(r["fatos"]["faltantes"]) if r["fatos"]["faltantes"] else "Nenhum"
            linhas.extend([
                "",
                f"**Checklist de fatos:** {r['fatos']['encontrados']}/{r['fatos']['total']} ({r['fatos']['taxa_pct']}%) | Faltantes: {falt}",
            ])

        if r.get("juiz"):
            j = r["juiz"]
            linhas.extend([
                "",
                f"**Avaliação do Juiz LLM:** Fidelidade `{j['fidelidade']}/10` · Coerência `{j['coerencia']}/10` · Completude `{j['completude']}/10` — *{j['justificativa']}*",
            ])

        linhas.extend(["", "---", ""])

    return "\n".join(linhas)


def registrar_historico_avaliacao(caminho_historico, info_execucao, scorecard):
    """Adiciona o resumo desta rodada em historico_avaliacoes.json para acompanhar evolução."""
    if caminho_historico.exists():
        try:
            historico = json.loads(caminho_historico.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            historico = []
    else:
        historico = []

    historico.append(
        {
            "executado_em": info_execucao["executado_em"],
            "llm_model": info_execucao["llm_model"],
            "embedding_model": info_execucao["embedding_model"],
            "top_k": info_execucao["top_k"],
            "top_n": info_execucao["top_n"],
            "usar_rerank": info_execucao["usar_rerank"],
            "status_geral": scorecard["status_geral"],
            "recall_at_k_pct": scorecard["retrieval"]["recall_at_k_pct"],
            "top1_hit_rate_pct": scorecard["retrieval"]["top1_hit_rate_pct"],
            "reducao_ruido_pct": scorecard["reranking"]["reducao_ruido_pct"],
            "protecao_fora_base_pct": scorecard["reranking"]["protecao_fora_base_pct"],
            "cobertura_fatos_pct": scorecard["respostas"]["cobertura_fatos_pct"],
            "fidelidade_media": scorecard["respostas"]["fidelidade_media"],
            "coerencia_media": scorecard["respostas"]["coerencia_media"],
            "completude_media": scorecard["respostas"]["completude_media"],
            "nota_geral_media": scorecard["respostas"]["nota_geral_media"],
        }
    )

    caminho_historico.write_text(
        json.dumps(historico, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return historico


def main():
    parser = argparse.ArgumentParser(description="Roda as 9 perguntas do enunciado, mede qualidade do RAG e salva evidências.")
    parser.add_argument("--reindex", action="store_true", help="Recria o índice no ChromaDB antes dos testes.")
    parser.add_argument("--top-k", type=int, default=None, help="Altera o Top-K da busca.")
    parser.add_argument("--top-n", type=int, default=None, help="Altera o Top-N do reranking.")
    parser.add_argument("--no-rerank", action="store_true", help="Executa sem reranking para comparação.")
    parser.add_argument("--sem-juiz", action="store_true", help="Pula as notas do Juiz LLM (roda só métricas determinísticas).")
    args = parser.parse_args()

    config = carregar_config()
    colecao = abrir_colecao_chroma(config, limpar=False)
    if args.reindex or colecao.count() == 0:
        print("Indexando chunks no ChromaDB...")
        resumo = indexar_chunks(config, limpar=args.reindex)
        print(f"Indexados {resumo['total_chunks']} chunks ({resumo['dimensao_embedding']} dimensões).")

    status_indice = inspecionar_indice(config, incluir_texto=False)
    top_k = args.top_k if args.top_k is not None else config.top_k
    top_n = args.top_n if args.top_n is not None else config.rerank_top_n
    usar_rerank = False if args.no_rerank else config.use_rerank

    resultados = []
    for caso in PERGUNTAS_TESTE:
        print(f"\n[{caso['id']}/9] {caso['pergunta']}")
        estado = consultar_assistente(
            pergunta=caso["pergunta"],
            config=config,
            top_k=top_k,
            rerank_top_n=top_n,
            usar_rerank=usar_rerank,
        )

        recuperados = [asdict(c) for c in estado.get("chunks_recuperados", [])]
        rerankeados = [asdict(c) for c in estado.get("chunks_rerankeados", [])]
        selecionados = [asdict(c) for c in estado.get("chunks_selecionados", [])]
        resposta = estado.get("resposta", "")

        busca_ok, selecao_ok = avaliar_resultado_caso(caso, recuperados, selecionados, resposta)
        fatos = verificar_fatos_resposta(resposta, caso.get("fatos_esperados", []))

        juiz = None
        if not args.sem_juiz:
            juiz = avaliar_resposta_juiz(
                caso["pergunta"],
                resposta,
                selecionados,
                caso["resposta_esperada"],
                config,
            )

        print("  Top-K:", [c["chunk_id"] for c in recuperados], "| Selecionados:", [c["chunk_id"] for c in selecionados])
        print(f"  Fatos: {fatos['encontrados']}/{fatos['total']} ({fatos['taxa_pct']}%)", end="")
        if juiz:
            print(f" | Juiz: F={juiz['fidelidade']} C={juiz['coerencia']} Comp={juiz['completude']}")
        else:
            print()

        resultados.append(
            {
                **caso,
                "chunks_recuperados": recuperados,
                "chunks_rerankeados": rerankeados,
                "chunks_selecionados": selecionados,
                "resposta_gerada": resposta,
                "busca_ok": busca_ok,
                "selecao_ok": selecao_ok,
                "fatos": fatos,
                "juiz": juiz,
            }
        )

    scorecard = calcular_scorecard_rag(resultados, status_indice)
    info_execucao = {
        "executado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "llm_model": config.llm_model,
        "embedding_model": config.embedding_model,
        "temperature": config.temperature,
        "collection_name": config.collection_name,
        "top_k": top_k,
        "top_n": top_n,
        "usar_rerank": usar_rerank,
        "juiz_ativo": not args.sem_juiz,
    }

    caminho_md = PASTA_PROJETO / "evidencias_testes.md"
    caminho_json = PASTA_PROJETO / "evidencias_testes.json"
    caminho_hist = PASTA_PROJETO / "historico_avaliacoes.json"

    caminho_md.write_text(
        gerar_relatorio_markdown(resultados, info_execucao, scorecard, status_indice),
        encoding="utf-8",
    )
    caminho_json.write_text(
        json.dumps(
            {
                "config": info_execucao,
                "status_indice": {k: v for k, v in status_indice.items() if k != "chunks"},
                "scorecard": scorecard,
                "resultados": resultados,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    registrar_historico_avaliacao(caminho_hist, info_execucao, scorecard)

    print(f"\n=== Scorecard Final: {scorecard['status_geral']} ===")
    print(f"  Recall@{top_k}: {scorecard['retrieval']['recall_at_k_pct']}% | Top-1: {scorecard['retrieval']['top1_hit_rate_pct']}%")
    print(f"  Redução de ruído: {scorecard['reranking']['reducao_ruido_pct']}% | Fatos: {scorecard['respostas']['cobertura_fatos_pct']}%")
    if scorecard["respostas"]["nota_geral_media"] is not None:
        print(f"  Nota média Juiz LLM: {scorecard['respostas']['nota_geral_media']}/10")
    print(f"\nRelatório salvo em: {caminho_md}")
    print(f"JSON salvo em: {caminho_json}")
    print(f"Histórico atualizado em: {caminho_hist}")


if __name__ == "__main__":
    main()
