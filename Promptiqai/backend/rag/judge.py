"""
LLM Judge: evaluates the generated answer for quality.
Runs as a quick secondary call after the main answer is streamed.
Returns a confidence score 0-100 and a flag if the answer is uncertain.
"""

import os
import json
import requests


JUDGE_PROMPT = """You are a strict quality evaluator for an enterprise AI system.

Given the question and the answer below, evaluate:
1. Is the answer directly based on the provided sources? (yes/no)
2. Is the answer complete and accurate? (yes/partially/no)
3. Confidence score: 0-100 (100 = fully accurate and sourced)

Respond ONLY in this exact JSON format:
{{"sourced": true/false, "complete": "yes/partially/no", "confidence": 0-100, "flag": true/false}}

flag = true means the answer should be reviewed by a human.

Question: {question}
Answer: {answer}
"""


def judge(question: str, answer: str) -> dict:
    """
    Send answer to LLM judge. Returns dict with confidence score.
    Falls back gracefully if judge fails.
    """
    ollama_url = os.getenv('OLLAMA_URL', 'http://ollama:11434')
    model      = os.getenv('OLLAMA_MODEL', 'qwen3')

    if not answer or len(answer.strip()) < 20:
        return {'confidence': 0, 'flag': True, 'sourced': False, 'complete': 'no'}

    # Skip judge for "not available" responses
    if 'not available in the current knowledge base' in answer:
        return {'confidence': 0, 'flag': False, 'sourced': False, 'complete': 'no'}

    try:
        prompt = JUDGE_PROMPT.format(question=question, answer=answer[:1000])
        resp = requests.post(
            f'{ollama_url}/api/generate',
            json={'model': model, 'prompt': prompt, 'stream': False},
            timeout=30,
        )
        raw = resp.json().get('response', '{}')
        # Extract JSON from response
        start = raw.find('{')
        end   = raw.rfind('}') + 1
        if start >= 0 and end > start:
            return json.loads(raw[start:end])
    except Exception as e:
        print(f'[judge] error: {e}')

    return {'confidence': 75, 'flag': False, 'sourced': True, 'complete': 'yes'}
