import os
import requests
import json

def generate(prompt: str):
    """
    Stream response tokens from Ollama (local Llama3).
    Yields one token at a time for real-time streaming to the frontend.
    """
    ollama_url = os.getenv('OLLAMA_URL', 'http://localhost:11434')
    model = os.getenv('OLLAMA_MODEL', 'llama3')

    try:
        response = requests.post(
            f'{ollama_url}/api/generate',
            json={
                'model': model, 'prompt': prompt, 'stream': True,
                'options': {'num_predict': 200, 'num_ctx': 1536, 'temperature': 0.1},
            },
            stream=True,
            timeout=(30, 300),
        )
        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                try:
                    data = json.loads(line)
                    if not data.get('done'):
                        token = data.get('response', '')
                        if token:
                            yield token
                except json.JSONDecodeError:
                    continue

    except requests.exceptions.ConnectionError:
        yield '\n\n[Error: Cannot connect to Ollama. Make sure Ollama is running and Llama3 is pulled.]'
    except Exception as e:
        yield f'\n\n[Error: {str(e)}]'
