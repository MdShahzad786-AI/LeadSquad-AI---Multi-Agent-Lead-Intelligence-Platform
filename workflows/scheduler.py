"""
SCOUT Autonomous Scheduling Service
Leverages APScheduler to manage recurring background discovery, audits,
lead scoring, and email draft creation with error recovery.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from database.db import get_db, init_db
from workflows.states import ScoutGraphState
from workflows.scout_graph import ScoutGraphOrchestrator

logger = logging.getLogger(__name__)


class ScoutScheduler:
    """
    Manages autonomous recurring lead generation runs without manual trigger.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ScoutScheduler, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.scheduler = BackgroundScheduler(daemon=True)
        self.orchestrator = ScoutGraphOrchestrator()
        self.execution_history: List[Dict[str, Any]] = []
        self._initialized = True
        init_db()

    def start(self):
        """Starts the background scheduler thread."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("SCOUT Background Scheduler started.")

    def shutdown(self, wait: bool = False):
        """Stops the background scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            logger.info("SCOUT Background Scheduler shut down.")

    def add_recurring_job(
        self,
        job_id: str,
        location: str,
        service: str,
        categories: Optional[List[str]] = None,
        limit: int = 10,
        hours_interval: Optional[int] = None,
        cron_expression: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Schedules a recurring discovery cycle (e.g. every 24 hours or via cron).
        """
        self.start()

        # Remove existing if already present
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        if cron_expression:
            # Cron format: e.g. "0 9 * * *" for daily at 9am
            parts = cron_expression.split()
            if len(parts) == 5:
                trigger = CronTrigger(
                    minute=parts[0], hour=parts[1], day=parts[2], month=parts[3], day_of_week=parts[4]
                )
            else:
                trigger = IntervalTrigger(hours=24)
        else:
            trigger = IntervalTrigger(hours=hours_interval or 24)

        self.scheduler.add_job(
            func=self.execute_scheduled_discovery,
            trigger=trigger,
            id=job_id,
            name=f"Discovery for {location} ({service})",
            args=[location, service, categories, limit],
            replace_existing=True
        )

        job = self.scheduler.get_job(job_id)
        next_run = job.next_run_time if job else None

        return {
            "status": "scheduled",
            "job_id": job_id,
            "location": location,
            "service": service,
            "next_run_time": next_run.isoformat() if next_run else None
        }

    def execute_scheduled_discovery(
        self,
        location: str,
        service: str,
        categories: Optional[List[str]],
        limit: int
    ) -> Dict[str, Any]:
        """
        Target function executed by the background scheduler.
        """
        logger.info(f"[Scheduler] Executing scheduled discovery: '{location}', '{service}'")
        run_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "location": location,
            "service": service,
            "status": "running"
        }

        with get_db() as db:
            state = ScoutGraphState(
                location=location,
                agency_service=service,
                categories=categories or [],
                total_limit=limit
            )
            final_state = self.orchestrator.run_graph(db, state)

            run_record.update({
                "status": "completed" if final_state.is_completed else "failed",
                "discovered": final_state.total_discovered,
                "qualified": final_state.total_qualified,
                "high_priority": final_state.high_priority_count,
                "no_website": final_state.no_website_count,
                "errors": final_state.errors
            })

        self.execution_history.append(run_record)
        return run_record

    def list_scheduled_jobs(self) -> List[Dict[str, Any]]:
        """Lists active scheduled discovery jobs."""
        jobs = []
        for j in self.scheduler.get_jobs():
            jobs.append({
                "id": j.id,
                "name": j.name,
                "next_run_time": j.next_run_time.isoformat() if j.next_run_time else None
            })
        return jobs

    def remove_job(self, job_id: str) -> bool:
        """Removes a job by identifier."""
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            return True
        return False
