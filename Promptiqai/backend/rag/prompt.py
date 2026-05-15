def build_prompt(context_chunks: list, question: str, history: list = None) -> str:
    """
    Build RAG prompt with:
    - Conversation history (last N turns)
    - Retrieved + re-ranked source documents
    - Strict grounding instruction
    """
    if not context_chunks:
        context = 'No relevant documents were found in the knowledge base.'
    else:
        context = '\n\n---\n\n'.join([
            f"[Source {i+1} | Doc: {c['doc_id']} | Dept: {c['department']} | Type: {c.get('doc_type','unknown')}]\n{c['content']}"
            for i, c in enumerate(context_chunks)
        ])

    history_block = ''
    if history:
        turns = []
        for msg in history:
            prefix = 'User' if msg['role'] == 'user' else 'Assistant'
            turns.append(f"{prefix}: {msg['content']}")
        history_block = '\n--- CONVERSATION HISTORY ---\n' + '\n'.join(turns) + '\n--- END HISTORY ---\n\n'

    return f"""You are PromptIQ, a secure enterprise AI assistant.
Answer using ONLY the source documents below. Be concise and factual.
Use bullet points for lists. Cite which Source number you used.
If the answer is not in the documents, say exactly:
"This information is not available in the current knowledge base."
Do NOT guess or use general knowledge outside the documents.

{history_block}--- SOURCE DOCUMENTS ---
{context}
--- END OF SOURCES ---

Question: {question}

Answer:"""
