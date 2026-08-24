"""
Workflow Scheduler — APScheduler-based cron scheduler for automated workflow execution.
Manages scheduled workflows and triggers them at configured intervals.
"""

import threading
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

_scheduler = None
_scheduler_lock = threading.Lock()


def get_scheduler() -> BackgroundScheduler:
    """Get or create the singleton scheduler instance."""
    global _scheduler
    with _scheduler_lock:
        if _scheduler is None:
            _scheduler = BackgroundScheduler(
                job_defaults={'coalesce': True, 'max_instances': 1}
            )
            _scheduler.start()
            print('[scheduler] APScheduler started')
        return _scheduler


def schedule_workflow(workflow_id: int, cron_expression: str):
    """
    Schedule a workflow to run on a cron schedule.

    Args:
        workflow_id: The workflow to schedule
        cron_expression: Cron string e.g. '0 9 * * *' (daily at 9am)
                         or '*/30 * * * *' (every 30 min)
    """
    scheduler = get_scheduler()
    job_id = f'workflow_{workflow_id}'

    # Remove existing job if any
    existing = scheduler.get_job(job_id)
    if existing:
        scheduler.remove_job(job_id)

    if not cron_expression or not cron_expression.strip():
        print(f'[scheduler] No cron for workflow {workflow_id}, skipping')
        return

    try:
        # Parse cron expression (5 fields: min hour day month weekday)
        parts = cron_expression.strip().split()
        if len(parts) == 5:
            trigger = CronTrigger(
                minute=parts[0], hour=parts[1], day=parts[2],
                month=parts[3], day_of_week=parts[4]
            )
        elif len(parts) == 6:
            # Extended format with seconds
            trigger = CronTrigger(
                second=parts[0], minute=parts[1], hour=parts[2],
                day=parts[3], month=parts[4], day_of_week=parts[5]
            )
        else:
            print(f'[scheduler] Invalid cron: {cron_expression}')
            return

        scheduler.add_job(
            _execute_workflow_job,
            trigger=trigger,
            id=job_id,
            args=[workflow_id],
            name=f'Workflow {workflow_id}',
            replace_existing=True
        )
        print(f'[scheduler] Scheduled workflow {workflow_id}: {cron_expression}')

    except Exception as e:
        print(f'[scheduler] Failed to schedule workflow {workflow_id}: {e}')


def unschedule_workflow(workflow_id: int):
    """Remove a workflow from the scheduler."""
    scheduler = get_scheduler()
    job_id = f'workflow_{workflow_id}'
    try:
        existing = scheduler.get_job(job_id)
        if existing:
            scheduler.remove_job(job_id)
            print(f'[scheduler] Unscheduled workflow {workflow_id}')
    except Exception as e:
        print(f'[scheduler] Error unscheduling workflow {workflow_id}: {e}')


def load_all_schedules():
    """Load and schedule all active workflows with cron expressions from DB."""
    from .models import get_all_workflows
    workflows = get_all_workflows()
    scheduled_count = 0
    for wf in workflows:
        if wf.get('is_active') and wf.get('schedule_cron'):
            schedule_workflow(wf['id'], wf['schedule_cron'])
            scheduled_count += 1
    print(f'[scheduler] Loaded {scheduled_count} scheduled workflows')


def get_scheduled_jobs() -> list:
    """Return list of all scheduled jobs for monitoring."""
    scheduler = get_scheduler()
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            'id': job.id,
            'name': job.name,
            'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
            'trigger': str(job.trigger),
        })
    return jobs


def _execute_workflow_job(workflow_id: int):
    """Callback function executed by the scheduler."""
    from .engine import run_workflow
    print(f'[scheduler] Triggering workflow {workflow_id}')
    try:
        result = run_workflow(workflow_id, triggered_by='schedule')
        status = result.get('status', 'unknown')
        print(f'[scheduler] Workflow {workflow_id} completed: {status}')
    except Exception as e:
        print(f'[scheduler] Workflow {workflow_id} failed: {e}')
