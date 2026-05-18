from .retriever import retrieve
from .prompt    import build_prompt
from .generator import generate


def rag_query(
    question:   str,
    user_id:    int  = None,
    department: str  = None,
    history:    list = None,
):
    # ES KNN is already semantically ranked — use top 3 directly
    chunks = retrieve(question, top_k=3, department=department)
    prompt = build_prompt(chunks, question, history=history or [])
    sources = [
        {'doc_id': c['doc_id'], 'dept': c['department'], 'score': round(c['score'], 3)}
        for c in chunks
    ]
    return generate(prompt), sources
