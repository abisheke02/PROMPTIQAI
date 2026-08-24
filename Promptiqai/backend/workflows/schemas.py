"""
Workflow Pydantic Schemas — request/response validation for Workflow API.
"""

from pydantic import BaseModel
from typing import Optional, List


class WorkflowCreate(BaseModel):
    name: str
    description: str = ''
    agent_id: Optional[int] = None
    schedule_cron: str = ''
    tools: List[str] = []
    trigger_type: str = 'manual'


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    agent_id: Optional[int] = None
    schedule_cron: Optional[str] = None
    tools: Optional[List[str]] = None
    trigger_type: Optional[str] = None
    is_active: Optional[bool] = None


class WorkflowExecuteRequest(BaseModel):
    input: str = ''
    params: dict = {}
