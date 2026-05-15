import os
import requests

ELASTIC_URL = os.getenv('ELASTIC_URL', 'http://localhost:9200')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
INDEX_NAME = 'promptiq_docs'


def _embed(text: str) -> list:
    """Embed text using Ollama nomic-embed-text (768 dims, no PyTorch needed)."""
    response = requests.post(
        f'{OLLAMA_URL}/api/embeddings',
        json={'model': 'nomic-embed-text', 'prompt': text},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()['embedding']


def retrieve(query: str, top_k: int = 5, department: str = None) -> list:
    """
    Embed the query and find the most similar chunks in Elasticsearch.
    Returns list of dicts: {content, doc_id, department, score}
    """
    q_vector = _embed(query)

    knn_inner = {
        'field': 'vector',
        'query_vector': q_vector,
        'k': top_k,
        'num_candidates': 50,
    }

    # Filter must be INSIDE the knn object (ES 8.x requirement)
    if department:
        knn_inner['filter'] = {'term': {'department': department}}

    knn_query = {'knn': knn_inner}

    try:
        resp = requests.post(
            f'{ELASTIC_URL}/{INDEX_NAME}/_search',
            json=knn_query,
            headers={'Content-Type': 'application/json'},
            timeout=30,
        )
        resp.raise_for_status()
        results = resp.json()
        return [
            {
                'content': hit['_source']['content'],
                'doc_id': hit['_source']['doc_id'],
                'department': hit['_source'].get('department', 'unknown'),
                'doc_type': hit['_source'].get('doc_type', 'unknown'),
                'score': hit['_score'],
            }
            for hit in results['hits']['hits']
        ]
    except Exception as e:
        print(f'[retriever] Elasticsearch error: {e}')
        return []
