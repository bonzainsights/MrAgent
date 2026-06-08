"""APScheduler-based cron system for scheduled agent tasks."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from uuid import uuid4

from mragent.config.defaults import JOBS_DB


logger = logging.getLogger(__name__)


class AgentCron:
    """Manages scheduled agent tasks using APScheduler."""

    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or JOBS_DB
        self._scheduler = None
        self._tasks: list[dict[str, Any]] = []

    def _get_scheduler(self):
        """Lazy-initialize the scheduler."""
        if self._scheduler is None:
            from apscheduler.schedulers.background import BackgroundScheduler
            from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

            self.db_path.parent.mkdir(parents=True, exist_ok=True)

            self._scheduler = BackgroundScheduler(
                jobstores={
                    "default": SQLAlchemyJobStore(
                        url=f"sqlite:///{self.db_path}"
                    )
                }
            )
        return self._scheduler

    def start(self) -> None:
        """Start the scheduler."""
        scheduler = self._get_scheduler()
        if not scheduler.running:
            scheduler.start()

    def stop(self) -> None:
        """Stop the scheduler."""
        if self._scheduler and self._scheduler.running:
            self._scheduler.shutdown(wait=False)

    def add_task(
        self,
        schedule: str,
        prompt: str,
        project_path: str = "",
        provider: str = "",
        model: str = "",
    ) -> str:
        """Add a recurring agent task.

        Args:
            schedule: Cron expression (e.g., '*/30 * * * *' for every 30 min)
            prompt: The task prompt for the agent
            project_path: Working directory for the task
            provider: Provider to use
            model: Model to use

        Returns:
            Task ID
        """
        from apscheduler.triggers.cron import CronTrigger

        task_id = str(uuid4())[:8]
        scheduler = self._get_scheduler()

        scheduler.add_job(
            self._execute_task,
            CronTrigger.from_crontab(schedule),
            args=[task_id, prompt, project_path, provider, model],
            id=task_id,
            name=prompt[:50],
            replace_existing=True,
        )

        if not scheduler.running:
            scheduler.start()

        return task_id

    def remove_task(self, task_id: str) -> bool:
        """Remove a scheduled task."""
        scheduler = self._get_scheduler()
        try:
            scheduler.remove_job(task_id)
            return True
        except Exception:
            return False

    def pause_task(self, task_id: str) -> bool:
        """Pause a scheduled task."""
        scheduler = self._get_scheduler()
        try:
            scheduler.pause_job(task_id)
            return True
        except Exception:
            return False

    def resume_task(self, task_id: str) -> bool:
        """Resume a paused task."""
        scheduler = self._get_scheduler()
        try:
            scheduler.resume_job(task_id)
            return True
        except Exception:
            return False

    def list_tasks(self) -> list[dict[str, Any]]:
        """List all scheduled tasks."""
        scheduler = self._get_scheduler()
        tasks = []
        for job in scheduler.get_jobs():
            tasks.append({
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time) if job.next_run_time else "paused",
                "trigger": str(job.trigger),
                "paused": job.next_run_time is None,
            })
        return tasks

    async def _execute_task(
        self,
        task_id: str,
        prompt: str,
        project_path: str,
        provider: str,
        model: str,
    ) -> None:
        """Execute an agent task in headless mode."""
        logger.info(f"Executing scheduled task {task_id}: {prompt[:50]}")

        # This will be connected to the full agent loop in the app.py integration
        # For now, log the execution
        try:
            from mragent.config.settings import get_settings
            settings = get_settings()

            log_file = settings.logs_dir / f"task_{task_id}.log"
            with open(log_file, "a") as f:
                from datetime import datetime
                f.write(f"\n[{datetime.now().isoformat()}] Task: {prompt}\n")
                f.write(f"Status: Executed (headless agent not yet connected)\n")

        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
