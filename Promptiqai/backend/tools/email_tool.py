"""
Email Tool — send email notifications via SMTP.
Configure via: SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
"""

import os, smtplib, json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from langchain.tools import tool


SMTP_HOST = os.getenv('SMTP_HOST', '')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
SMTP_FROM = os.getenv('SMTP_FROM', 'noreply@enterpriseiq.local')


@tool
def send_email_notification(email_spec: str) -> str:
    """
    Send an email notification.
    Input: JSON string with keys: to (required, email address), subject (required),
           body (required, text content), cc (optional, comma-separated emails).
    Example: {"to": "admin@company.com", "subject": "Alert", "body": "Server CPU > 90%"}
    Returns: delivery status.
    """
    try:
        spec = json.loads(email_spec)
    except json.JSONDecodeError:
        return "❌ Invalid input. Provide JSON with 'to', 'subject', and 'body' keys."

    to_addr  = spec.get('to', '')
    subject  = spec.get('subject', 'EnterpriseIQ Notification')
    body     = spec.get('body', '')
    cc       = spec.get('cc', '')

    if not to_addr:
        return "❌ No recipient specified. Include 'to' field with email address."
    if not body:
        return "❌ No email body specified. Include 'body' field with content."

    if not SMTP_HOST:
        return _demo_send(to_addr, subject, body)

    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_FROM
        msg['To'] = to_addr
        msg['Subject'] = subject
        if cc:
            msg['Cc'] = cc

        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            if SMTP_USER and SMTP_PASSWORD:
                server.login(SMTP_USER, SMTP_PASSWORD)

            recipients = [to_addr]
            if cc:
                recipients.extend([addr.strip() for addr in cc.split(',')])

            server.sendmail(SMTP_FROM, recipients, msg.as_string())

        return (
            f"✅ Email sent successfully.\n"
            f"To: {to_addr}\n"
            f"Subject: {subject}\n"
            f"Body preview: {body[:100]}..."
        )

    except smtplib.SMTPAuthenticationError:
        return "❌ SMTP authentication failed. Check SMTP_USER and SMTP_PASSWORD."
    except smtplib.SMTPConnectError:
        return f"❌ Could not connect to SMTP server at {SMTP_HOST}:{SMTP_PORT}"
    except Exception as e:
        return f"❌ Email sending error: {str(e)}"


def _demo_send(to_addr: str, subject: str, body: str) -> str:
    """Demo response when SMTP is not configured."""
    return (
        f"✅ [DEMO MODE] Email notification prepared.\n"
        f"To: {to_addr}\n"
        f"Subject: {subject}\n"
        f"Body: {body[:200]}\n"
        f"Note: Set SMTP_HOST environment variable to enable real email delivery."
    )
