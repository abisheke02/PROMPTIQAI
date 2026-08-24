"""
REST API Tool — generic HTTP tool for calling any REST endpoint.
Agents use this for integrations that don't have a dedicated connector.
"""

import requests, json
from langchain.tools import tool


@tool
def call_rest_api(request_spec: str) -> str:
    """
    Make an HTTP request to any REST API endpoint.
    Input: JSON string with keys: url (required), method (GET/POST/PUT/DELETE),
           headers (object), body (object), timeout (int seconds).
    Example: {"url": "https://api.example.com/status", "method": "GET"}
    Returns: HTTP status code and response body.
    """
    try:
        spec = json.loads(request_spec)
    except json.JSONDecodeError:
        # If input is just a URL string, treat as GET
        spec = {'url': request_spec.strip(), 'method': 'GET'}

    url     = spec.get('url', '')
    method  = spec.get('method', 'GET').upper()
    headers = spec.get('headers', {})
    body    = spec.get('body', None)
    timeout = spec.get('timeout', 15)

    if not url:
        return "❌ No URL provided. Pass a JSON with 'url' key."

    # Safety check — block internal/private IPs in production
    blocked_prefixes = ['http://localhost', 'http://127.0.0.1', 'http://0.0.0.0']
    if any(url.startswith(p) for p in blocked_prefixes):
        return "❌ Requests to localhost are blocked for security. Use an external URL."

    try:
        if method == 'GET':
            resp = requests.get(url, headers=headers, timeout=timeout)
        elif method == 'POST':
            resp = requests.post(url, headers=headers, json=body, timeout=timeout)
        elif method == 'PUT':
            resp = requests.put(url, headers=headers, json=body, timeout=timeout)
        elif method == 'DELETE':
            resp = requests.delete(url, headers=headers, timeout=timeout)
        else:
            return f"❌ Unsupported HTTP method: {method}"

        # Format response
        status = resp.status_code
        content_type = resp.headers.get('Content-Type', '')

        if 'json' in content_type:
            try:
                body_text = json.dumps(resp.json(), indent=2)[:2000]
            except Exception:
                body_text = resp.text[:2000]
        else:
            body_text = resp.text[:2000]

        return (
            f"HTTP {method} {url}\n"
            f"Status: {status}\n"
            f"Content-Type: {content_type}\n"
            f"Response:\n{body_text}"
        )

    except requests.Timeout:
        return f"❌ Request timed out after {timeout}s: {url}"
    except requests.ConnectionError:
        return f"❌ Connection failed: {url} — check if the service is reachable."
    except Exception as e:
        return f"❌ REST API error: {str(e)}"
