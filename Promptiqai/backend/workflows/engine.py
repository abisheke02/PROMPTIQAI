"""
Workflow Execution Engine — orchestrates agent execution within workflow context.
Handles execution lifecycle: start → run agent → track results → complete.
"""

import time
from .models import create_execution, complete_execution, get_workflow_by_id
from agents.models import get_agent_by_id
from agents.executor import execute_agent


def run_workflow(workflow_id: int, user_input: str = '', triggered_by: str = 'manual') -> dict:
    """
    Execute a workflow end-to-end:
    1. Load workflow config
    2. Load linked agent
    3. Create execution record
    4. Run agent with workflow tools
    5. Record results

    Args:
        workflow_id: The workflow to execute
        user_input: Optional input/context for the agent
        triggered_by: 'manual', 'schedule', or 'webhook'

    Returns:
        Execution result dict with status, output, metrics
    """
    workflow = get_workflow_by_id(workflow_id)
    if not workflow:
        return {'status': 'failed', 'error': f'Workflow {workflow_id} not found'}

    if not workflow['is_active']:
        return {'status': 'failed', 'error': 'Workflow is disabled'}

    # Create execution record
    execution_id = create_execution(workflow_id, triggered_by)
    if not execution_id:
        return {'status': 'failed', 'error': 'Could not create execution record'}

    start_time = time.time()

    try:
        # Load agent config
        agent_id = workflow.get('agent_id')
        if agent_id:
            agent = get_agent_by_id(agent_id)
            if not agent:
                raise ValueError(f"Linked agent (ID={agent_id}) not found")
        else:
            # No linked agent — use a generic execution agent
            agent = {
                'system_prompt': (
                    f"You are executing workflow '{workflow['name']}'. "
                    f"Description: {workflow['description']}. "
                    f"Complete the task using the available tools."
                ),
                'tools_config': workflow.get('tools', []),
                'model_config': {'temperature': 0.1},
            }

        # Override tools with workflow-specific tools if defined
        if workflow.get('tools'):
            agent = dict(agent)  # copy
            agent['tools_config'] = workflow['tools']

        # Build the execution input
        if not user_input:
            user_input = (
                f"Execute workflow: {workflow['name']}. "
                f"Task: {workflow['description']}. "
                f"Perform the required analysis or action and provide a comprehensive result."
            )

        # Execute the agent
        result = execute_agent(agent, user_input)

        duration_ms = int((time.time() - start_time) * 1000)
        status = result.get('status', 'failed')
        output = result.get('output', '')
        tokens = result.get('tokens_used', 0)
        tools_used = result.get('tools_used', [])

        # Complete execution record
        complete_execution(
            execution_id=execution_id,
            status=status,
            result_summary=output[:2000],
            tokens_used=tokens,
            duration_ms=duration_ms,
            tools_used=tools_used,
            error_message=result.get('error', '')
        )

        return {
            'execution_id': execution_id,
            'workflow_id': workflow_id,
            'workflow_name': workflow['name'],
            'status': status,
            'output': output,
            'tokens_used': tokens,
            'duration_ms': duration_ms,
            'tools_used': tools_used,
        }

    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        error_msg = str(e)

        complete_execution(
            execution_id=execution_id,
            status='failed',
            result_summary='',
            tokens_used=0,
            duration_ms=duration_ms,
            tools_used=[],
            error_message=error_msg
        )

        return {
            'execution_id': execution_id,
            'workflow_id': workflow_id,
            'status': 'failed',
            'output': '',
            'error': error_msg,
            'duration_ms': duration_ms,
        }
