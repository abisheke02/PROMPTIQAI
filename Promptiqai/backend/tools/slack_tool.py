"""
Slack Tool — send messages to Slack channels via webhook or Bot API.
Configure via: SLACK_WEBHOOK_URL or SLACK_BOT_TOKEN
"""

import os, requests, json
from langchain.tools import tool


SLACK_WEBHOOK_URL = os.getenv('SLACK_WEBHOOK_URL', '')
SLACK_BOT_TOKEN   = os.getenv('SLACK_BOT_TOKEN', '')


@tool
def send_slack_message(message_spec: str) -> str:
    """
    Send a message to a Slack channel.
    Input: JSON string with keys: channel (optional, default #general),
           text (required, message content), blocks (optional, Slack Block Kit JSON).
    Example: {"channel": "#alerts", "text": "🚨 Server CPU at 95%"}
    Returns: delivery status.
    """
    try:
        spec = json.loads(message_spec)
    except json.JSONDecodeError:
        # If plain text passed, send as-is
        spec = {'text': message_spec.strip()}

    channel = spec.get('channel', '#general')
    text    = spec.get('text', '')
    blocks  = spec.get('blocks', None)

    if not text and not blocks:
        return "❌ No message content. Include 'text' or 'blocks' field."

    # Try webhook first (simpler setup)
    if SLACK_WEBHOOK_URL:
        return _send_via_webhook(channel, text, blocks)

    # Try Bot API
    if SLACK_BOT_TOKEN:
        return _send_via_bot_api(channel, text, blocks)

    # Demo mode
    return _demo_send(channel, text)


def _send_via_webhook(channel: str, text: str, blocks: list = None) -> str:
    """Send via Slack Incoming Webhook."""
    try:
        payload = {'text': text}
        if blocks:
            payload['blocks'] = blocks

        resp = requests.post(
            SLACK_WEBHOOK_URL,
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )

        if resp.status_code == 200 and resp.text == 'ok':
            return (
                f"✅ Slack message sent via webhook.\n"
                f"Channel: {channel}\n"
                f"Message: {text[:200]}"
            )
        else:
            return f"❌ Slack webhook error: HTTP {resp.status_code} — {resp.text[:200]}"

    except Exception as e:
        return f"❌ Slack webhook error: {str(e)}"


def _send_via_bot_api(channel: str, text: str, blocks: list = None) -> str:
    """Send via Slack Bot API (chat.postMessage)."""
    try:
        payload = {
            'channel': channel,
            'text': text,
        }
        if blocks:
            payload['blocks'] = blocks

        resp = requests.post(
            'https://slack.com/api/chat.postMessage',
            headers={
                'Authorization': f'Bearer {SLACK_BOT_TOKEN}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=10
        )

        data = resp.json()
        if data.get('ok'):
            return (
                f"✅ Slack message sent via Bot API.\n"
                f"Channel: {channel}\n"
                f"Timestamp: {data.get('ts', '')}\n"
                f"Message: {text[:200]}"
            )
        else:
            return f"❌ Slack API error: {data.get('error', 'unknown error')}"

    except Exception as e:
        return f"❌ Slack Bot API error: {str(e)}"


def _demo_send(channel: str, text: str) -> str:
    """Demo response when Slack is not configured."""
    return (
        f"✅ [DEMO MODE] Slack message prepared.\n"
        f"Channel: {channel}\n"
        f"Message: {text[:300]}\n"
        f"Note: Set SLACK_WEBHOOK_URL or SLACK_BOT_TOKEN to enable real delivery."
    )
