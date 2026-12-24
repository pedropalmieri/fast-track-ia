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
from src.indexing import abrir_colecao_chroma, indexar_chunks

# As 9 perguntas de avaliacao fornecidas no enunciado do desafio.
PERGUNTAS_TESTE = [
    {
        "id": 1,
        "tipo": "Pergunta direta",
        "pergunta": "Qual é o limite diário de reembolso para despesas com alimentação?",
        "chunks_esperados": ["006"],
        "resposta_esperada": (
            "O limite de reembolso para despesas com alimentação é de R$ 120,00 por dia de viagem, "
            "contemplando café da manhã, almoço e jantar. Bebidas alcoólicas não são reembolsáveis."
        ),
    },
    {
        "id": 2,
        "tipo": "Combinacao de informacoes",
        "pergunta": "Se eu retornar de uma viagem na segunda-feira, até quando preciso apresentar a prestação de contas?",
        "chunks_esperados": ["010"],
        "resposta_esperada": (
            "A prestação de contas deve ser apresentada em até 5 dias úteis após o retorno. "
            "Retornando na segunda-feira e desconsiderando feriados, o prazo termina na segunda-feira seguinte."
        ),
    },
    {
        "id": 3,
        "tipo": "Multiplos chunks",
        "pergunta": "Quais são os limites financeiros para hospedagem e alimentação durante uma viagem corporativa?",
        "chunks_esperados": ["005", "006"],
        "resposta_esperada": (
            "Hospedagem: R$ 350,00 por diária (incluindo taxas obrigatórias; acima disso exige autorização prévia da diretoria). "
            "Alimentação: R$ 120,00 por dia de viagem (café da manhã, almoço e jantar; sem bebidas alcoólicas)."
        ),
    },
    {
        "id": 4,
        "tipo": "Interpretacao de regras",
        "pergunta": "Posso comprar uma passagem aérea em classe executiva se o voo for muito longo?",
        "chunks_esperados": ["004"],
        "resposta_esperada": (
            "As passagens devem ser compradas preferencialmente na classe econômica. "
            "Classe executiva não é permitida, salvo autorização excepcional e formal da diretoria. "
            "A duração do voo, sozinha, não libera a compra."
        ),
    },
    {
        "id": 5,
        "tipo": "Combinacao de informacoes e calculo",
        "pergunta": "Vou realizar uma viagem com despesas estimadas em R$ 4.000,00. Qual é o valor máximo que posso solicitar como adiantamento?",
        "chunks_esperados": ["012"],
        "resposta_esperada": (
            "O adiantamento não pode ultrapassar 70% da estimativa total das despesas autorizadas: "
            "R$ 4.000,00 × 70% = R$ 2.800,00, sujeito à aprovação do gestor imediato."
        ),
    },
    {
        "id": 6,
        "tipo": "Informacoes relacionadas",
        "pergunta": "Se eu receber um adiantamento de R$ 3.000,00 e gastar apenas R$ 2.400,00, o que devo fazer?",
        "chunks_esperados": ["013"],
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
        "resposta_esperada": (
            "A documentação disponibilizada não informa se é permitido levar acompanhantes. "
            "O assistente não deve inventar uma regra nem usar conhecimento externo."
        ),
    },
    {
        "id": 8,
        "tipo": "Identificacao de excecao",
        "pergunta": "Preciso viajar amanhã para atender uma emergência. Posso solicitar a viagem sem cumprir os 7 dias de antecedência?",
        "chunks_esperados": ["014"],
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
        "resposta_esperada": (
            "O setor financeiro tem até 10 dias úteis após o recebimento da prestação completa para analisar "
            "e até 5 dias úteis após a aprovação para pagar (máximo de até 15 dias úteis)."
        ),
    },
]


def avaliar_resultado_caso(caso, chunks_recuperados, chunks_selecionados, resposta):
    """Confere se os chunks esperados apareceram na busca e na selecao final."""
    esperados = set(caso["chunks_esperados"])
    ids_recuperados = {c["chunk_id"] for c in chunks_recuperados}
    ids_selecionados = {c["chunk_id"] for c in chunks_selecionados}

    if esperados:
        return esperados.issubset(ids_recuperados), esperados.issubset(ids_selecionados)

    # Para pergunta fora da base (teste 7): vale se bloqueou tudo ou assumiu ausencia.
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


def gerar_relatorio_markdown(resultados, info_execucao):
    """Monta o relatorio em Markdown com as evidencias de cada uma das 9 perguntas."""
    total = len(resultados)
    acertos_busca = sum(1 for r in resultados if r["busca_ok"])
    acertos_final = sum(1 for r in resultados if r["selecao_ok"])

    linhas = [
        "# Evidencias de Testes - Assistente Corporativo",
        "",
        f"- **Data da execucao:** `{info_execucao['executado_em']}`",
        f"- **Modelo LLM:** `{info_execucao['llm_model']}` (temperatura `{info_execucao['temperature']}`)",
        f"- **Modelo de embedding:** `{info_execucao['embedding_model']}`",
        f"- **Banco vetorial:** ChromaDB (`{info_execucao['collection_name']}`)",
        f"- **Top-K:** `{info_execucao['top_k']}` | **Reranking:** `{'ligado' if info_execucao['usar_rerank'] else 'desligado'}` (Top-N: `{info_execucao['top_n']}`)",
        "",
        "## Resumo",
        "",
        f"- Total de perguntas testadas: **{total}**",
        f"- Chunks esperados encontrados na busca Top-K: **{acertos_busca}/{total}**",
        f"- Chunks esperados mantidos apos reranking/filtro: **{acertos_final}/{total}**",
        "",
        "| # | Tipo | Esperado | Recuperados (Top-K) | Selecionados | Status |",
        "|---:|---|---|---|---|---|",
    ]

    for r in resultados:
        esperado = ", ".join(r["chunks_esperados"]) if r["chunks_esperados"] else "Nenhum (fora da base)"
        recuperados = ", ".join(c["chunk_id"] for c in r["chunks_recuperados"])
        selecionados = ", ".join(c["chunk_id"] for c in r["chunks_selecionados"]) or "Nenhum"
        status = "OK" if r["selecao_ok"] else "Revisar"
        linhas.append(f"| {r['id']} | {r['tipo']} | {esperado} | {recuperados} | {selecionados} | {status} |")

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
            "| Ordem | Chunk | Titulo | Similaridade | Nota Rerank | Motivo |",
            "|---:|---|---|---:|---:|---|",
        ])

        notas_por_id = {c["chunk_id"]: c for c in r["chunks_rerankeados"]}
        for idx, c in enumerate(r["chunks_recuperados"], start=1):
            rr = notas_por_id.get(c["chunk_id"], c)
            nota = f"{rr['nota_rerank']:.1f}/10" if rr.get("nota_rerank") is not None else "-"
            motivo = (rr.get("motivo_rerank") or "-").replace("|", "/")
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
            "**Referencia esperada (enunciado):**",
            "",
            r["resposta_esperada"],
            "",
            "---",
            "",
        ])

    return "\n".join(linhas)


def main():
    parser = argparse.ArgumentParser(description="Roda as 9 perguntas do enunciado e salva evidencias.")
    parser.add_argument("--reindex", action="store_true", help="Recria o indice no ChromaDB antes dos testes.")
    parser.add_argument("--top-k", type=int, default=None, help="Altera o Top-K da busca.")
    parser.add_argument("--top-n", type=int, default=None, help="Altera o Top-N do reranking.")
    parser.add_argument("--no-rerank", action="store_true", help="Executa sem reranking.")
    args = parser.parse_args()

    config = carregar_config()
    colecao = abrir_colecao_chroma(config, limpar=False)
    if args.reindex or colecao.count() == 0:
        print("Indexando chunks no ChromaDB...")
        resumo = indexar_chunks(config, limpar=args.reindex)
        print(f"Indexados {resumo['total_chunks']} chunks ({resumo['dimensao_embedding']} dimensoes).")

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

        print("  Top-K:", [c["chunk_id"] for c in recuperados])
        print("  Selecionados:", [c["chunk_id"] for c in selecionados])
        print("  Resposta:", resposta)

        resultados.append(
            {
                **caso,
                "chunks_recuperados": recuperados,
                "chunks_rerankeados": rerankeados,
                "chunks_selecionados": selecionados,
                "resposta_gerada": resposta,
                "busca_ok": busca_ok,
                "selecao_ok": selecao_ok,
            }
        )

    info_execucao = {
        "executado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "llm_model": config.llm_model,
        "embedding_model": config.embedding_model,
        "temperature": config.temperature,
        "collection_name": config.collection_name,
        "top_k": top_k,
        "top_n": top_n,
        "usar_rerank": usar_rerank,
    }

    caminho_md = PASTA_PROJETO / "evidencias_testes.md"
    caminho_json = PASTA_PROJETO / "evidencias_testes.json"

    caminho_md.write_text(gerar_relatorio_markdown(resultados, info_execucao), encoding="utf-8")
    caminho_json.write_text(
        json.dumps({"config": info_execucao, "resultados": resultados}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"\nRelatorio salvo em: {caminho_md}")
    print(f"JSON salvo em: {caminho_json}")


if __name__ == "__main__":
    main()
