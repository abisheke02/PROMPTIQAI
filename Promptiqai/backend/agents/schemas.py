"""
Agent Pydantic Schemas — request/response validation for Agent CRUD API.
"""

from pydantic import BaseModel, ConfigDict
from typing import Optional, List


class AgentCreate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: str
    type: str = 'custom'
    description: str = ''
    system_prompt: str = ''
    tools_config: List[str] = []
    model_settings: dict = {}


class AgentUpdate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    tools_config: Optional[List[str]] = None
    model_settings: Optional[dict] = None
    is_active: Optional[bool] = None


class AgentRunRequest(BaseModel):
    input: str
    department: Optional[str] = None
    session_id: Optional[str] = None


class AgentResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: int
    name: str
    type: str
    description: str
    system_prompt: str
    tools_config: list
    model_settings: dict
    created_by: Optional[int]
    created_at: Optional[str]
    updated_at: Optional[str]
    is_active: bool
    run_count: int
    last_run_at: Optional[str]
    last_run_status: Optional[str]
