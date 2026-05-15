"""
Jira Connector — fetches issues, sprints, and project data.
Supports Jira Cloud and Jira Server via REST API v3.
No SDK needed — pure requests.
"""

import os, requests
from datetime import datetime, timedelta


class JiraConnector:
    def __init__(self):
        self.host  = os.getenv('JIRA_HOST', '')          # e.g. https://yourco.atlassian.net
        self.email = os.getenv('JIRA_EMAIL', '')
        self.token = os.getenv('JIRA_TOKEN', '')         # API token from id.atlassian.com
        self.auth  = (self.email, self.token)
        self.headers = {'Accept': 'application/json', 'Content-Type': 'application/json'}

    def _get(self, path: str, params: dict = None) -> dict:
        if not self.host:
            return {'error': 'JIRA_HOST not configured'}
        r = requests.get(
            f'{self.host}/rest/api/3/{path}',
            auth=self.auth, headers=self.headers,
            params=params, timeout=15
        )
        r.raise_for_status()
        return r.json()

    def get_issues(self, project: str = None, status: str = None,
                   assignee: str = None, days: int = 7) -> list:
        """Fetch issues with optional filters."""
        jql_parts = []
        if project:
            jql_parts.append(f'project = "{project}"')
        if status:
            jql_parts.append(f'status = "{status}"')
        if assignee:
            jql_parts.append(f'assignee = "{assignee}"')
        since = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        jql_parts.append(f'updated >= "{since}"')

        jql = ' AND '.join(jql_parts) if jql_parts else 'ORDER BY updated DESC'
        data = self._get('search', {
            'jql': jql,
            'fields': 'summary,status,assignee,priority,updated,issuetype,labels',
            'maxResults': 50,
        })
        issues = []
        for i in data.get('issues', []):
            f = i['fields']
            issues.append({
                'key':      i['key'],
                'summary':  f.get('summary', ''),
                'status':   f.get('status', {}).get('name', ''),
                'assignee': (f.get('assignee') or {}).get('displayName', 'Unassigned'),
                'priority': (f.get('priority') or {}).get('name', ''),
                'type':     (f.get('issuetype') or {}).get('name', ''),
                'updated':  f.get('updated', ''),
                'labels':   f.get('labels', []),
            })
        return issues

    def get_sprint_summary(self, board_id: str) -> dict:
        """Get current sprint status for a board."""
        try:
            data = requests.get(
                f'{self.host}/rest/agile/1.0/board/{board_id}/sprint',
                auth=self.auth, headers=self.headers,
                params={'state': 'active'}, timeout=15
            ).json()
            sprint = data.get('values', [{}])[0]
            sprint_id = sprint.get('id')
            if not sprint_id:
                return {'error': 'No active sprint'}

            issues = requests.get(
                f'{self.host}/rest/agile/1.0/sprint/{sprint_id}/issue',
                auth=self.auth, headers=self.headers, timeout=15
            ).json().get('issues', [])

            done    = sum(1 for i in issues if i['fields']['status']['name'] in ('Done', 'Closed'))
            in_prog = sum(1 for i in issues if i['fields']['status']['name'] == 'In Progress')
            todo    = len(issues) - done - in_prog

            return {
                'sprint_name': sprint.get('name', ''),
                'start_date':  sprint.get('startDate', ''),
                'end_date':    sprint.get('endDate', ''),
                'total':       len(issues),
                'done':        done,
                'in_progress': in_prog,
                'todo':        todo,
                'completion':  f'{round(done / len(issues) * 100)}%' if issues else '0%',
            }
        except Exception as e:
            return {'error': str(e)}

    def get_completed_this_week(self, project: str = None) -> list:
        """Issues completed in the last 7 days — for CEO/manager weekly reports."""
        return self.get_issues(project=project, status='Done', days=7)

    def get_stuck_issues(self, project: str = None, days_idle: int = 5) -> list:
        """Issues in progress but not updated for N days."""
        since = (datetime.now() - timedelta(days=days_idle)).strftime('%Y-%m-%d')
        jql_parts = [f'status = "In Progress"', f'updated <= "{since}"']
        if project:
            jql_parts.insert(0, f'project = "{project}"')
        jql = ' AND '.join(jql_parts)
        data = self._get('search', {'jql': jql, 'fields': 'summary,assignee,updated,priority', 'maxResults': 20})
        return [
            {
                'key':     i['key'],
                'summary': i['fields'].get('summary', ''),
                'assignee':(i['fields'].get('assignee') or {}).get('displayName', 'Unassigned'),
                'updated': i['fields'].get('updated', ''),
                'days_idle': days_idle,
            }
            for i in data.get('issues', [])
        ]

    def format_for_rag(self, issues: list, context: str = 'issues') -> str:
        """Convert Jira data to text for RAG indexing."""
        if not issues:
            return f'No {context} found.'
        lines = [f'Jira {context} report (as of {datetime.now().strftime("%Y-%m-%d")}):']
        for i in issues:
            lines.append(
                f"- [{i.get('key', '')}] {i.get('summary', '')} | "
                f"Status: {i.get('status', '')} | "
                f"Assignee: {i.get('assignee', '')} | "
                f"Priority: {i.get('priority', '')}"
            )
        return '\n'.join(lines)


# Singleton
_connector = None
def get_jira() -> JiraConnector:
    global _connector
    if _connector is None:
        _connector = JiraConnector()
    return _connector
