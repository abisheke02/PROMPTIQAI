from .retriever import retrieve
from .prompt import build_prompt
from .generator import generate


def rag_query(question: str, user_id: int = None, department: str = None):
    """
    Full RAG pipeline:
    1. Retrieve relevant chunks from Elasticsearch (with optional dept filter)
    2. Build a structured prompt with context
    3. Stream the response from Llama3 via Ollama

    Returns: (token_generator, sources_list)
    """
    chunks = retrieve(question, top_k=5, department=department)
    prompt = build_prompt(chunks, question)
    sources = [
        {'doc_id': c['doc_id'], 'dept': c['department']}
        for c in chunks
    ]
    return generate(prompt), sources


# ── CLI test ──────────────────────────────────────────────
if __name__ == '__main__':
    import sys
    q = ' '.join(sys.argv[1:]) or 'What loans were approved in retail banking?'
    print(f'\nQuestion: {q}\n')
    gen, sources = rag_query(q)
    print(f'Sources: {sources}\n')
    print('Answer: ', end='', flush=True)
    for token in gen:
        print(token, end='', flush=True)
    print()
