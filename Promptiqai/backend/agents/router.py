"""
Agent API Router — CRUD + execution endpoints for AI agents.
All routes require JWT authentication.
"""

import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from .schemas import AgentCreate, AgentUpdate, AgentRunRequest
from .models import (
    get_all_agents, get_agent_by_id, create_agent,
    update_agent, delete_agent, increment_run_count
)
from .executor import execute_agent, execute_agent_streaming

router = APIRouter(prefix='/agents', tags=['Agents'])


# Import auth dependency from main app
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jose import jwt, JWTError
from fastapi import Header
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = os.getenv('JWT_SECRET', 'change-me-in-production')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/auth/login')


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {'id': int(payload['sub']), 'email': payload['email'], 'role': payload['role']}
    except JWTError:
        raise HTTPException(status_code=401, detail='Invalid or expired token')


# ── List all agents ──────────────────────────────────────────────────────────
@router.get('')
async def list_agents(user=Depends(get_current_user)):
    """Get all agents visible to the current user."""
    agents = get_all_agents()
    return {'agents': agents, 'total': len(agents)}


# ── Get single agent ─────────────────────────────────────────────────────────
@router.get('/{agent_id}')
async def get_agent(agent_id: int, user=Depends(get_current_user)):
    """Get a specific agent by ID."""
    agent = get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail='Agent not found')
    return agent


# ── Create agent ─────────────────────────────────────────────────────────────
@router.post('')
async def create_new_agent(req: AgentCreate, user=Depends(get_current_user)):
    """Create a new custom agent."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')

    agent = create_agent(
        name=req.name, type=req.type, description=req.description,
        system_prompt=req.system_prompt, tools_config=req.tools_config,
        model_config=req.model_settings, created_by=user['id']
    )
    if not agent:
        raise HTTPException(status_code=500, detail='Failed to create agent')
    return agent


# ── Update agent ─────────────────────────────────────────────────────────────
@router.put('/{agent_id}')
async def update_existing_agent(agent_id: int, req: AgentUpdate, user=Depends(get_current_user)):
    """Update an agent's configuration."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')

    existing = get_agent_by_id(agent_id)
    if not existing:
        raise HTTPException(status_code=404, detail='Agent not found')

    update_data = req.dict(exclude_unset=True)
    if 'model_settings' in update_data:
        update_data['model_config'] = update_data.pop('model_settings')
    updated = update_agent(agent_id, **update_data)
    if not updated:
        raise HTTPException(status_code=500, detail='Failed to update agent')
    return updated


# ── Delete agent ─────────────────────────────────────────────────────────────
@router.delete('/{agent_id}')
async def delete_existing_agent(agent_id: int, user=Depends(get_current_user)):
    """Delete an agent."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')

    existing = get_agent_by_id(agent_id)
    if not existing:
        raise HTTPException(status_code=404, detail='Agent not found')

    success = delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=500, detail='Failed to delete agent')
    return {'status': 'deleted', 'id': agent_id}


# ── Run agent ────────────────────────────────────────────────────────────────
@router.post('/{agent_id}/run')
async def run_agent(agent_id: int, req: AgentRunRequest, user=Depends(get_current_user)):
    """Execute an agent with given input. Returns streaming response."""
    agent = get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail='Agent not found')
    if not agent['is_active']:
        raise HTTPException(status_code=400, detail='Agent is disabled')

    # Execute and track
    result = execute_agent(agent, req.input)
    status = result.get('status', 'failed')
    increment_run_count(agent_id, status)

    return {
        'agent_id': agent_id,
        'agent_name': agent['name'],
        'input': req.input,
        'output': result.get('output', ''),
        'tools_used': result.get('tools_used', []),
        'tokens_used': result.get('tokens_used', 0),
        'duration_ms': result.get('duration_ms', 0),
        'status': status,
    }


# ── Run agent (streaming) ────────────────────────────────────────────────────
@router.post('/{agent_id}/stream')
async def run_agent_stream(agent_id: int, req: AgentRunRequest, user=Depends(get_current_user)):
    """Execute an agent with streaming token output."""
    agent = get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail='Agent not found')
    if not agent['is_active']:
        raise HTTPException(status_code=400, detail='Agent is disabled')

    increment_run_count(agent_id, 'running')

    def stream():
        for token in execute_agent_streaming(agent, req.input):
            yield token

    return StreamingResponse(stream(), media_type='text/event-stream')
