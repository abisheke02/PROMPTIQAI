from .retriever import retrieve
from .reranker  import rerank
from .prompt    import build_prompt
from .generator import generate


def rag_query(
    question:   str,
    user_id:    int  = None,
    department: str  = None,
    history:    list = None,   # conversation history [{role, content}]
):
    """
    Full RAG pipeline:
    1. Retrieve top-10 chunks from Elasticsearch
    2. Re-rank using keyword + vector hybrid scoring (policy docs boosted)
    3. Build prompt with conversation history
    4. Stream response from Qwen3/Llama3 via Ollama

    Returns: (token_generator, sources_list)
    """
    # Step 1 — Retrieve more candidates for re-ranking
    chunks = retrieve(question, top_k=10, department=department)

    # Step 2 — Re-rank and keep top 5
    ranked = rerank(question, chunks, top_k=5)

    # Step 3 — Build prompt with history
    prompt = build_prompt(ranked, question, history=history or [])

    # Step 4 — Stream answer
    sources = [
        {'doc_id': c['doc_id'], 'dept': c['department'], 'score': round(c.get('final_score', c['score']), 3)}
        for c in ranked
    ]

    return generate(prompt), sources
