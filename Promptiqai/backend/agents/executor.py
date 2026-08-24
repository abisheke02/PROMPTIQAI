"""
Agent Executor — runs an agent with its configured tools and system prompt.
Leverages LangChain ReAct agent with dynamically-loaded tools from the registry.
"""

import os, json, time
from langchain_ollama import OllamaLLM
from langchain.tools import tool
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub

OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://ollama:11434')
DEFAULT_MODEL = os.getenv('OLLAMA_MODEL', 'llama3')


def execute_agent(agent_config: dict, user_input: str, history: list = None) -> dict:
    """
    Execute an agent given its configuration and user input.

    Args:
        agent_config: Dict with keys: system_prompt, tools_config, model_config
        user_input: The user's question or task
        history: Optional conversation history

    Returns:
        Dict with: output (str), tool_used (str), tokens_used (int), duration_ms (int), status (str)
    """
    start_time = time.time()

    try:
        # Load tools from registry
        from tools.registry import get_tools_by_names
        tool_names = agent_config.get('tools_config', [])
        tools = get_tools_by_names(tool_names)

        # Also include the built-in document search tool
        from rag.retriever import retrieve
        from rag.reranker import rerank

        @tool
        def search_documents(query: str) -> str:
            """Search internal policy documents, procedures, and guidelines.
            Use this for questions about policies, rules, procedures, or compliance."""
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

        all_tools = [search_documents] + tools

        # Configure LLM
        model_config = agent_config.get('model_config', {})
        model_name = model_config.get('model', DEFAULT_MODEL)
        temperature = model_config.get('temperature', 0.1)

        llm = OllamaLLM(
            base_url=OLLAMA_URL,
            model=model_name,
            temperature=temperature,
        )

        # Build agent with system prompt
        system_prompt = agent_config.get('system_prompt', '')
        prompt = hub.pull('hwchase17/react')

        # Inject system context into the prompt
        if system_prompt:
            prompt.messages[0].prompt.template = (
                system_prompt + "\n\n" + prompt.messages[0].prompt.template
            )

        agent = create_react_agent(llm, all_tools, prompt)
        executor = AgentExecutor(
            agent=agent,
            tools=all_tools,
            verbose=False,
            handle_parsing_errors=True,
            max_iterations=6,
            return_intermediate_steps=True,
        )

        # Run
        result = executor.invoke({'input': user_input})
        output = result.get('output', 'No output generated.')

        # Determine which tools were used
        steps = result.get('intermediate_steps', [])
        tools_used = list(set(step[0].tool for step in steps)) if steps else ['none']

        duration_ms = int((time.time() - start_time) * 1000)

        # Estimate tokens (rough: 4 chars per token)
        tokens_used = (len(user_input) + len(output) + len(system_prompt)) // 4

        return {
            'output': output,
            'tools_used': tools_used,
            'tokens_used': tokens_used,
            'duration_ms': duration_ms,
            'status': 'success',
            'steps': len(steps),
        }

    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        return {
            'output': f'Agent execution failed: {str(e)}',
            'tools_used': [],
            'tokens_used': 0,
            'duration_ms': duration_ms,
            'status': 'failed',
            'error': str(e),
            'steps': 0,
        }


def execute_agent_streaming(agent_config: dict, user_input: str, history: list = None):
    """
    Execute an agent and yield output tokens for streaming response.
    Returns a generator of token strings.
    """
    result = execute_agent(agent_config, user_input, history)
    output = result.get('output', '')

    # Stream word by word for consistent UI experience
    words = output.split(' ')
    for i, word in enumerate(words):
        yield word + ('' if i == len(words) - 1 else ' ')

    # Yield metadata as final JSON line
    yield '\n\n---\n'
    yield json.dumps({
        'tools_used': result.get('tools_used', []),
        'tokens_used': result.get('tokens_used', 0),
        'duration_ms': result.get('duration_ms', 0),
        'status': result.get('status', 'unknown'),
    })
