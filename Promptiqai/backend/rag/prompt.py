def build_prompt(context_chunks: list, question: str) -> str:
    """
    Assemble a RAG prompt: context documents + user question.
    The model is instructed to answer ONLY from the provided context.
    """
    if not context_chunks:
        context = 'No relevant documents were found in the knowledge base.'
    else:
        context = '\n\n---\n\n'.join([
            f"[Source {i+1} | Doc: {c['doc_id']} | Dept: {c['department']}]\n{c['content']}"
            for i, c in enumerate(context_chunks)
        ])

    return f"""You are PromptIQ, a secure enterprise AI assistant for a bank.
Answer the question using ONLY the source documents provided below.
Be concise, factual, and well-structured. Use bullet points for lists.
Always cite which Source number you used (e.g. "Source 1").
If the answer is not in the documents, say exactly: "This information is not available in the current knowledge base."
Do NOT guess, speculate, or use general knowledge outside the documents.

--- SOURCE DOCUMENTS ---
{context}
--- END OF SOURCES ---

Question: {question}

Answer:"""
