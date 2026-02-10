import time
import threading
import traceback
from typing import Callable, Dict, Any
from mcp_travel_editor.db.repo import Repository

class JobQueue:
    def __init__(self, repo: Repository):
        self.repo = repo

    def enqueue(self, job_type: str, payload: Dict[str, Any]) -> str:
        job_id = f"job_{int(time.time()*1000)}"
        self.repo.create_job(job_id, job_type, payload)
        return job_id

    def get_next(self):
        return self.repo.get_next_job()

    def update_status(self, job_id: str, status: str, progress: float = 0.0, error: str = None):
        self.repo.update_job(job_id, status, progress, error)
