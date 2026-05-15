"""
HRMS Connector — fetches employee data, leaves, attendance, headcount.
Supports generic REST HRMS APIs (Darwinbox, Keka, BambooHR, SAP HCM).
Configure via env vars — no SDK needed.
"""

import os, requests
from datetime import datetime, timedelta


class HRMSConnector:
    def __init__(self):
        self.host    = os.getenv('HRMS_HOST', '')       # e.g. https://yourco.darwinbox.in
        self.token   = os.getenv('HRMS_TOKEN', '')
        self.api_key = os.getenv('HRMS_API_KEY', '')
        self.headers = {
            'Authorization': f'Bearer {self.token}',
            'X-API-KEY': self.api_key,
            'Content-Type': 'application/json',
        }

    def _get(self, path: str, params: dict = None) -> dict:
        if not self.host:
            return {'error': 'HRMS_HOST not configured — set HRMS_HOST, HRMS_TOKEN in .env'}
        r = requests.get(
            f'{self.host}/api/v1/{path}',
            headers=self.headers, params=params, timeout=15
        )
        r.raise_for_status()
        return r.json()

    def get_employees(self, department: str = None, status: str = 'active') -> list:
        """List employees with optional department filter."""
        params = {'status': status}
        if department:
            params['department'] = department
        data = self._get('employees', params)
        return data.get('data', data.get('employees', []))

    def get_leave_report(self, min_days: int = 0, department: str = None,
                          month: str = None) -> list:
        """
        Get employees with leave data.
        Use min_days to filter — e.g. employees with >10 days leave.
        """
        params = {}
        if month:
            params['month'] = month
        else:
            params['year'] = datetime.now().year
        if department:
            params['department'] = department

        data = self._get('leaves/report', params)
        records = data.get('data', data.get('leaves', []))

        if min_days > 0:
            records = [r for r in records if r.get('total_days', 0) >= min_days]

        return records

    def get_headcount(self) -> dict:
        """Get headcount summary by department."""
        data = self._get('employees/headcount')
        return data.get('data', data)

    def get_attrition(self, months: int = 3) -> dict:
        """Get attrition data for last N months."""
        since = (datetime.now() - timedelta(days=months * 30)).strftime('%Y-%m-%d')
        data  = self._get('employees/attrition', {'from': since})
        return data.get('data', data)

    def get_attendance_summary(self, department: str = None, month: str = None) -> list:
        """Get attendance percentage by employee."""
        params = {'month': month or datetime.now().strftime('%Y-%m')}
        if department:
            params['department'] = department
        data = self._get('attendance/summary', params)
        return data.get('data', data.get('records', []))

    def format_leave_report(self, records: list, min_days: int = 0) -> str:
        """Format leave data as text for AI answers."""
        if not records:
            return f'No employees found with {min_days}+ days leave.'
        lines = [f'Leave Report — Employees with {min_days}+ days leave ({datetime.now().strftime("%B %Y")}):']
        for r in records:
            name  = r.get('employee_name', r.get('name', 'Unknown'))
            emp_id = r.get('employee_id', r.get('id', ''))
            dept  = r.get('department', '')
            days  = r.get('total_days', r.get('days_taken', 0))
            type_ = r.get('leave_type', 'General')
            lines.append(f'- {name} ({emp_id}) | {dept} | {days} days | Type: {type_}')
        return '\n'.join(lines)

    def format_headcount(self, data: dict) -> str:
        """Format headcount as text."""
        lines = [f'Headcount Summary (as of {datetime.now().strftime("%Y-%m-%d")}):']
        for dept, count in data.items():
            if isinstance(count, (int, float)):
                lines.append(f'- {dept}: {count} employees')
        return '\n'.join(lines)


# Mock data for demo when HRMS is not configured
DEMO_LEAVE_DATA = [
    {'employee_name': 'Priya Kumar',   'employee_id': 'EMP001', 'department': 'Compliance',    'total_days': 14, 'leave_type': 'Medical'},
    {'employee_name': 'Rahul Sharma',  'employee_id': 'EMP002', 'department': 'Retail Banking', 'total_days': 12, 'leave_type': 'Personal'},
    {'employee_name': 'Anita Patel',   'employee_id': 'EMP003', 'department': 'Risk Management','total_days': 11, 'leave_type': 'Annual'},
    {'employee_name': 'Vikram Singh',  'employee_id': 'EMP004', 'department': 'IT',             'total_days': 18, 'leave_type': 'Medical'},
    {'employee_name': 'Deepa Nair',    'employee_id': 'EMP005', 'department': 'HR',             'total_days': 10, 'leave_type': 'Maternity'},
]

DEMO_HEADCOUNT = {
    'Retail Banking': 142, 'Compliance': 38, 'Risk Management': 29,
    'IT': 54, 'HR': 18, 'Finance': 31, 'Legal': 12,
}


def get_hrms() -> HRMSConnector:
    return HRMSConnector()


def get_leave_report_demo(min_days: int = 10) -> str:
    """Return demo leave data when HRMS is not connected."""
    connector = HRMSConnector()
    filtered  = [r for r in DEMO_LEAVE_DATA if r['total_days'] >= min_days]
    return connector.format_leave_report(filtered, min_days)


def get_headcount_demo() -> str:
    """Return demo headcount when HRMS is not connected."""
    connector = HRMSConnector()
    return connector.format_headcount(DEMO_HEADCOUNT)
