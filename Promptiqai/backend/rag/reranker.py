"""
Re-ranker: after ES vector search returns top-N chunks,
re-rank them using keyword overlap + vector score combination.
No extra LLM calls — fast and deterministic.
"""

import math
import re


def _keyword_score(query: str, content: str) -> float:
    """BM25-style keyword overlap score (simplified)."""
    query_terms = set(re.findall(r'\w+', query.lower()))
    content_terms = re.findall(r'\w+', content.lower())
    content_freq = {}
    for t in content_terms:
        content_freq[t] = content_freq.get(t, 0) + 1

    doc_len = len(content_terms)
    avg_len = 200  # approximate average chunk length in words
    k1, b = 1.5, 0.75

    score = 0.0
    for term in query_terms:
        if term in content_freq:
            tf = content_freq[term]
            idf = math.log(1 + 1.0 / (0.5 + 0.5))  # simplified IDF
            tf_norm = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avg_len))
            score += idf * tf_norm

    return score


def _policy_boost(chunk: dict) -> float:
    """Boost policy documents over customer records."""
    if chunk.get('doc_type') == 'policy':
        return 1.3
    if chunk.get('doc_type') == 'report':
        return 1.1
    return 1.0


def rerank(query: str, chunks: list, top_k: int = 5) -> list:
    """
    Re-rank chunks by combining:
    - Vector similarity score (from ES)
    - Keyword overlap score
    - Document type boost (policy > report > record)

    Returns top_k chunks in new order.
    """
    if not chunks:
        return []

    max_vec = max(c['score'] for c in chunks) or 1.0

    scored = []
    for chunk in chunks:
        vec_norm   = chunk['score'] / max_vec          # 0–1
        kw_score   = _keyword_score(query, chunk['content'])
        boost      = _policy_boost(chunk)
        final      = (vec_norm * 0.7 + min(kw_score, 1.0) * 0.3) * boost
        scored.append({**chunk, 'final_score': final})

    scored.sort(key=lambda x: x['final_score'], reverse=True)
    return scored[:top_k]
