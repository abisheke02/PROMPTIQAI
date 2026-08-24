"""
Ansible Tool — execute playbooks and get results via Ansible Tower/AWX REST API.
Configure via: ANSIBLE_URL, ANSIBLE_TOKEN
"""

import os, requests
from langchain.tools import tool


ANSIBLE_URL   = os.getenv('ANSIBLE_URL', '')
ANSIBLE_TOKEN = os.getenv('ANSIBLE_TOKEN', '')


@tool
def run_ansible_playbook(playbook_name: str) -> str:
    """
    Execute an Ansible playbook by name via AWX/Tower API.
    Input: playbook template name (e.g., 'patch-servers', 'configure-nginx', 'deploy-app').
    Returns: execution status and job ID.
    """
    if not ANSIBLE_URL:
        return _demo_run(playbook_name)

    try:
        headers = {
            'Authorization': f'Bearer {ANSIBLE_TOKEN}',
            'Content-Type': 'application/json',
        }

        # First find the job template by name
        search_url = f'{ANSIBLE_URL}/api/v2/job_templates/'
        response = requests.get(
            search_url, headers=headers,
            params={'name': playbook_name}, timeout=15
        )

        if response.status_code != 200:
            return f"❌ Failed to search templates: HTTP {response.status_code}"

        templates = response.json().get('results', [])
        if not templates:
            return f"❌ Playbook template '{playbook_name}' not found in AWX/Tower."

        template_id = templates[0]['id']
        template_name = templates[0]['name']

        # Launch the job
        launch_url = f'{ANSIBLE_URL}/api/v2/job_templates/{template_id}/launch/'
        launch_resp = requests.post(launch_url, headers=headers, json={}, timeout=30)

        if launch_resp.status_code in (200, 201):
            job_data = launch_resp.json()
            job_id = job_data.get('id', '?')
            return (
                f"✅ Ansible playbook launched successfully.\n"
                f"Playbook: {template_name}\n"
                f"Job ID: {job_id}\n"
                f"Status: {job_data.get('status', 'pending')}\n"
                f"Started: {job_data.get('created', 'now')}"
            )
        else:
            return f"❌ Failed to launch playbook: HTTP {launch_resp.status_code} — {launch_resp.text[:200]}"

    except requests.Timeout:
        return f"❌ Ansible Tower request timed out at {ANSIBLE_URL}"
    except Exception as e:
        return f"❌ Ansible error: {str(e)}"


def _demo_run(playbook_name: str) -> str:
    """Demo response when Ansible is not configured."""
    demo_results = {
        'patch-servers': 'Patched 12 servers (3 web, 5 app, 4 db). 0 failures.',
        'configure-nginx': 'Nginx configured on 3 web servers. SSL certs renewed.',
        'deploy-app': 'Application v2.4.1 deployed to staging (3 instances). Health checks passing.',
    }
    result = demo_results.get(playbook_name, f'Playbook "{playbook_name}" executed on 5 hosts. 0 failures.')
    return (
        f"✅ [DEMO MODE] Ansible playbook executed.\n"
        f"Playbook: {playbook_name}\n"
        f"Job ID: 1847\n"
        f"Status: SUCCESSFUL\n"
        f"Result: {result}\n"
        f"Note: Set ANSIBLE_URL environment variable to connect to AWX/Tower."
    )
