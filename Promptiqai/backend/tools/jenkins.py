"""
Jenkins Tool — trigger builds and check status via Jenkins REST API.
Configure via environment variables: JENKINS_URL, JENKINS_USER, JENKINS_TOKEN
"""

import os, requests
from langchain.tools import tool


JENKINS_URL   = os.getenv('JENKINS_URL', '')
JENKINS_USER  = os.getenv('JENKINS_USER', '')
JENKINS_TOKEN = os.getenv('JENKINS_TOKEN', '')


@tool
def trigger_jenkins_build(job_name: str) -> str:
    """
    Trigger a Jenkins build for the specified job.
    Input: the Jenkins job name (e.g., 'deploy-production', 'run-tests').
    Returns: build status confirmation or error message.
    """
    if not JENKINS_URL:
        return _demo_trigger(job_name)

    try:
        auth = (JENKINS_USER, JENKINS_TOKEN)
        url = f'{JENKINS_URL}/job/{job_name}/build'
        response = requests.post(url, auth=auth, timeout=15)

        if response.status_code in (200, 201):
            # Get the queue item location
            queue_url = response.headers.get('Location', '')
            return (
                f"✅ Jenkins build triggered successfully.\n"
                f"Job: {job_name}\n"
                f"Queue: {queue_url}\n"
                f"Status: QUEUED — build will start shortly."
            )
        elif response.status_code == 404:
            return f"❌ Jenkins job '{job_name}' not found. Check the job name."
        else:
            return f"❌ Jenkins returned status {response.status_code}: {response.text[:200]}"

    except requests.Timeout:
        return f"❌ Jenkins request timed out. Server may be unreachable at {JENKINS_URL}"
    except Exception as e:
        return f"❌ Jenkins error: {str(e)}"


@tool
def get_jenkins_build_status(job_name: str) -> str:
    """
    Get the latest build status for a Jenkins job.
    Input: the Jenkins job name.
    Returns: build number, status, duration, and timestamp.
    """
    if not JENKINS_URL:
        return _demo_status(job_name)

    try:
        auth = (JENKINS_USER, JENKINS_TOKEN)
        url = f'{JENKINS_URL}/job/{job_name}/lastBuild/api/json'
        response = requests.get(url, auth=auth, timeout=15)

        if response.status_code == 200:
            data = response.json()
            status = 'IN PROGRESS' if data.get('building') else data.get('result', 'UNKNOWN')
            duration_s = (data.get('duration', 0) or 0) // 1000
            return (
                f"Jenkins Build Status for '{job_name}':\n"
                f"Build #: {data.get('number', '?')}\n"
                f"Status: {status}\n"
                f"Duration: {duration_s}s\n"
                f"Started: {data.get('timestamp', 'unknown')}\n"
                f"URL: {data.get('url', '')}"
            )
        else:
            return f"❌ Could not fetch status for '{job_name}': HTTP {response.status_code}"

    except Exception as e:
        return f"❌ Jenkins status check error: {str(e)}"


def _demo_trigger(job_name: str) -> str:
    """Demo response when Jenkins is not configured."""
    return (
        f"✅ [DEMO MODE] Jenkins build triggered.\n"
        f"Job: {job_name}\n"
        f"Status: QUEUED (simulated)\n"
        f"Note: Set JENKINS_URL environment variable to connect to a real Jenkins instance."
    )


def _demo_status(job_name: str) -> str:
    """Demo response when Jenkins is not configured."""
    return (
        f"Jenkins Build Status for '{job_name}' [DEMO MODE]:\n"
        f"Build #: 42\n"
        f"Status: SUCCESS\n"
        f"Duration: 127s\n"
        f"Note: Set JENKINS_URL environment variable for real data."
    )
