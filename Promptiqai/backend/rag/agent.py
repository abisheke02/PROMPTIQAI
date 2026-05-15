"""
PromptIQ Agentic Layer — LangChain tool-routing agent.

The agent decides which tool to use based on the question:
  - search_documents  → RAG pipeline (policy questions, procedure lookups)
  - query_databricks  → SQL on Databricks (live data, counts, stats)
  - get_platform_stats → Postgres audit stats (usage, query counts)

Falls back to RAG if agent routing fails.
"""

import os, json, requests
from langchain_ollama import OllamaLLM
from langchain.tools   import tool
from langchain.agents  import create_react_agent, AgentExecutor
from langchain          import hub

from .retriever import retrieve
from .reranker  import rerank
from .prompt    import build_prompt
from .generator import generate

OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://ollama:11434')
MODEL      = os.getenv('OLLAMA_MODEL', 'llama3')
DB_HOST    = os.getenv('DATABRICKS_HOST', '')
DB_TOKEN   = os.getenv('DATABRICKS_TOKEN', '')
ES_URL     = os.getenv('ELASTIC_URL', 'http://elasticsearch:9200')


# ── Tools ─────────────────────────────────────────────────────────────────────

@tool
def search_documents(query: str) -> str:
    """
    Search internal policy documents, procedures, and guidelines.
    Use this for questions about policies, rules, procedures, or compliance.
    Input: the search query string.
    """
    try:
        chunks = retrieve(query, top_k=10)
        ranked = rerank(query, chunks, top_k=3)
        if not ranked:
            return 'No relevant documents found.'
        parts = []
        for i, c in enumerate(ranked):
            parts.append(f"[Source {i+1} | {c['doc_id']}]\n{c['content'][:500]}")
        return '\n\n'.join(parts)
    except Exception as e:
        return f'Document search error: {e}'


@tool
def query_databricks(sql: str) -> str:
    """
    Run a SQL query on Databricks to get live structured data.
    Use this for questions about specific counts, values, or live records.
    Input: a valid SQL SELECT statement.
    """
    if not DB_HOST or not DB_TOKEN:
        return 'Databricks not configured.'
    try:
        headers = {'Authorization': f'Bearer {DB_TOKEN}', 'Content-Type': 'application/json'}
        wh = requests.get(f'{DB_HOST}/api/2.0/sql/warehouses', headers=headers, timeout=10).json()
        wh_list = wh.get('warehouses', [])
        if not wh_list:
            return 'No Databricks warehouse available.'
        wh_id = next((w['id'] for w in wh_list if w.get('state') == 'RUNNING'), wh_list[0]['id'])
        r = requests.post(f'{DB_HOST}/api/2.0/sql/statements', headers=headers, json={
            'warehouse_id': wh_id, 'statement': sql, 'wait_timeout': '30s'
        }).json()
        if r.get('status', {}).get('state') != 'SUCCEEDED':
            return f"Query failed: {r.get('status', {}).get('error', {}).get('message', 'unknown error')}"
        rows = r.get('result', {}).get('data_array', [])
        cols = [c['name'] for c in r.get('manifest', {}).get('schema', {}).get('columns', [])]
        if not rows:
            return 'Query returned no results.'
        lines = [' | '.join(cols)]
        lines += [' | '.join(str(v) for v in row) for row in rows[:20]]
        return '\n'.join(lines)
    except Exception as e:
        return f'Databricks query error: {e}'


@tool
def get_platform_stats(query: str) -> str:
    """
    Get platform usage statistics from the audit log.
    Use this for questions about query counts, active users, or system usage.
    Input: what stats you need (e.g. 'total queries today', 'active users').
    """
    try:
        from db.audit import get_stats
        s = get_stats()
        return (
            f"Platform Stats:\n"
            f"Total queries: {s.get('total_queries', 0)}\n"
            f"Queries today: {s.get('queries_today', 0)}\n"
            f"Active users (7d): {s.get('active_users', 0)}\n"
            f"Recent queries: {len(s.get('recent_queries', []))}"
        )
    except Exception as e:
        return f'Stats error: {e}'


# ── Agent factory ─────────────────────────────────────────────────────────────

_agent_executor = None

def _get_agent():
    global _agent_executor
    if _agent_executor is not None:
        return _agent_executor
    try:
        llm   = OllamaLLM(base_url=OLLAMA_URL, model=MODEL, temperature=0)
        tools = [search_documents, query_databricks, get_platform_stats]
        prompt = hub.pull('hwchase17/react')
        agent  = create_react_agent(llm, tools, prompt)
        _agent_executor = AgentExecutor(
            agent=agent, tools=tools,
            verbose=False, handle_parsing_errors=True,
            max_iterations=4, return_intermediate_steps=False,
        )
    except Exception as e:
        print(f'[agent] init error: {e}')
        _agent_executor = None
    return _agent_executor


def _classify_intent(question: str) -> str:
    """Quick keyword-based intent classifier — no extra LLM call needed."""
    q = question.lower()
    data_keywords = ['how many', 'count', 'total', 'list all', 'show me all',
                     'which clients', 'who has', 'records', 'last month', 'quarter']
    stat_keywords = ['queries today', 'active users', 'platform usage', 'how many queries']

    if any(k in q for k in stat_keywords):
        return 'stats'
    if any(k in q for k in data_keywords):
        return 'databricks'
    return 'rag'  # default


# ── Public interface ──────────────────────────────────────────────────────────

def agentic_query(question: str, department: str = None, history: list = None):
    """
    Route question through agent or fall back to RAG pipeline.
    Returns (generator, sources, tool_used).
    """
    intent = _classify_intent(question)

    # For policy/procedure questions — use standard RAG (fast + reliable)
    if intent == 'rag':
        from .retriever import retrieve
        from .reranker  import rerank
        from .prompt    import build_prompt
        from .generator import generate
        chunks  = retrieve(question, top_k=10, department=department)
        ranked  = rerank(question, chunks, top_k=5)
        prompt  = build_prompt(ranked, question, history=history or [])
        sources = [{'doc_id': c['doc_id'], 'dept': c['department'],
                    'score': round(c.get('final_score', c['score']), 3)} for c in ranked]
        return generate(prompt), sources, 'rag'

    # For data/stats questions — try agent, fall back to RAG
    agent = _get_agent()
    if agent:
        try:
            result  = agent.invoke({'input': question})
            answer  = result.get('output', 'No answer generated.')
            sources = [{'doc_id': 'agent-tool', 'dept': 'system', 'score': 1.0}]

            def _stream_answer(text):
                # Stream word by word for consistent UI
                words = text.split(' ')
                for i, word in enumerate(words):
                    yield word + ('' if i == len(words) - 1 else ' ')

            return _stream_answer(answer), sources, intent
        except Exception as e:
            print(f'[agent] query error: {e}')

    # Fallback to RAG
    from .retriever import retrieve
    from .reranker  import rerank
    from .prompt    import build_prompt
    from .generator import generate
    chunks  = retrieve(question, top_k=10, department=department)
    ranked  = rerank(question, chunks, top_k=5)
    prompt  = build_prompt(ranked, question, history=history or [])
    sources = [{'doc_id': c['doc_id'], 'dept': c['department'],
                'score': round(c.get('final_score', c['score']), 3)} for c in ranked]
    return generate(prompt), sources, 'rag_fallback'
