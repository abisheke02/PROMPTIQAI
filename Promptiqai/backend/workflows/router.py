"""
Workflow API Router — CRUD + execution + scheduling endpoints.
All routes require JWT authentication.
"""

import os, sys
from fastapi import APIRouter, Depends, HTTPException

from .schemas import WorkflowCreate, WorkflowUpdate, WorkflowExecuteRequest
from .models import (
    get_all_workflows, get_workflow_by_id, create_workflow,
    update_workflow, delete_workflow, get_executions
)
from .engine import run_workflow
from .scheduler import schedule_workflow, unschedule_workflow, get_scheduled_jobs

router = APIRouter(prefix='/workflows', tags=['Workflows'])


# Import auth dependency
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jose import jwt, JWTError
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


# ── List all workflows ────────────────────────────────────────────────────────
@router.get('')
async def list_workflows(user=Depends(get_current_user)):
    """Get all workflows with execution stats."""
    workflows = get_all_workflows()
    return {'workflows': workflows, 'total': len(workflows)}


# ── Get single workflow ───────────────────────────────────────────────────────
@router.get('/{workflow_id}')
async def get_single_workflow(workflow_id: int, user=Depends(get_current_user)):
    """Get a workflow by ID with full details."""
    wf = get_workflow_by_id(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail='Workflow not found')
    return wf


# ── Create workflow ───────────────────────────────────────────────────────────
@router.post('')
async def create_new_workflow(req: WorkflowCreate, user=Depends(get_current_user)):
    """Create a new workflow."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')

    wf = create_workflow(
        name=req.name, description=req.description, agent_id=req.agent_id,
        schedule_cron=req.schedule_cron, tools=req.tools,
        trigger_type=req.trigger_type, created_by=user['id']
    )
    if not wf:
        raise HTTPException(status_code=500, detail='Failed to create workflow')

    # Register schedule if cron is provided
    if req.schedule_cron:
        schedule_workflow(wf['id'], req.schedule_cron)

    return wf


# ── Update workflow ───────────────────────────────────────────────────────────
@router.put('/{workflow_id}')
async def update_existing_workflow(workflow_id: int, req: WorkflowUpdate, user=Depends(get_current_user)):
    """Update a workflow's configuration."""
    if user['role'] not in ('admin', 'manager'):
        raise HTTPException(status_code=403, detail='Admin or manager role required')

    existing = get_workflow_by_id(workflow_id)
    if not existing:
        raise HTTPException(status_code=404, detail='Workflow not found')

    updated = update_workflow(workflow_id, **req.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=500, detail='Failed to update workflow')

    # Update schedule
    if req.schedule_cron is not None:
        if req.schedule_cron:
            schedule_workflow(workflow_id, req.schedule_cron)
        else:
            unschedule_workflow(workflow_id)

    return updated


# ── Delete workflow ───────────────────────────────────────────────────────────
@router.delete('/{workflow_id}')
async def delete_existing_workflow(workflow_id: int, user=Depends(get_current_user)):
    """Delete a workflow."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')

    existing = get_workflow_by_id(workflow_id)
    if not existing:
        raise HTTPException(status_code=404, detail='Workflow not found')

    unschedule_workflow(workflow_id)
    success = delete_workflow(workflow_id)
    if not success:
        raise HTTPException(status_code=500, detail='Failed to delete workflow')
    return {'status': 'deleted', 'id': workflow_id}


# ── Execute workflow ──────────────────────────────────────────────────────────
@router.post('/{workflow_id}/execute')
async def execute_workflow(workflow_id: int, req: WorkflowExecuteRequest, user=Depends(get_current_user)):
    """Execute a workflow immediately."""
    wf = get_workflow_by_id(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail='Workflow not found')
    if not wf['is_active']:
        raise HTTPException(status_code=400, detail='Workflow is disabled')

    result = run_workflow(workflow_id, user_input=req.input, triggered_by='manual')
    return result


# ── Get execution history ─────────────────────────────────────────────────────
@router.get('/{workflow_id}/executions')
async def get_workflow_executions(workflow_id: int, user=Depends(get_current_user)):
    """Get execution history for a workflow."""
    wf = get_workflow_by_id(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail='Workflow not found')

    executions = get_executions(workflow_id)
    return {'executions': executions, 'total': len(executions)}


# ── Get scheduled jobs ────────────────────────────────────────────────────────
@router.get('/scheduler/jobs')
async def list_scheduled_jobs(user=Depends(get_current_user)):
    """Get all currently scheduled jobs."""
    if user['role'] != 'admin':
        raise HTTPException(status_code=403, detail='Admin role required')
    return {'jobs': get_scheduled_jobs()}


# ── Get available tools ───────────────────────────────────────────────────────
@router.get('/tools/available')
async def list_available_tools(user=Depends(get_current_user)):
    """Get list of all available tools for workflow configuration."""
    from tools.registry import get_tool_metadata
    return {'tools': get_tool_metadata()}
