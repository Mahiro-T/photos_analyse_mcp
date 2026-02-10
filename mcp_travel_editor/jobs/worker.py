import time
import threading
import logging
import traceback
from typing import Dict, Any, Callable

from mcp_travel_editor.jobs.queue import JobQueue

logger = logging.getLogger(__name__)

class Worker:
    def __init__(self, queue: JobQueue):
        self.queue = queue
        self.handlers: Dict[str, Callable[[str, Dict[str, Any]], None]] = {}
        self.running = False
        self.thread = None

    def register_handler(self, job_type: str, handler: Callable[[str, Dict[str, Any]], None]):
        self.handlers[job_type] = handler

    def start_background(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)

    def _loop(self):
        while self.running:
            try:
                job = self.queue.get_next()
                if job:
                    self._process_job(job)
                else:
                    time.sleep(1)
            except Exception as e:
                logger.error(f"Worker loop error: {e}")
                time.sleep(5)

    def _process_job(self, job):
        job_id = job['job_id']
        job_type = job['job_type']
        payload = job.get('payload_json') # Note: payload_json is string in DB, need parsing?
        # Actually repo.py stores it as string but doesn't parse it back?
        # Let's check repo.py. It does json.dumps. But get_next_job returns dict(row).
        # So payload_json is a string. I need to parse it.
        import json
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except:
                pass # keep as is or error?

        logger.info(f"Processing job {job_id} ({job_type})")
        self.queue.update_status(job_id, 'running')

        handler = self.handlers.get(job_type)
        if not handler:
            self.queue.update_status(job_id, 'failed', error=f"No handler for {job_type}")
            return

        try:
            handler(job_id, payload)
            self.queue.update_status(job_id, 'done', progress=1.0)
        except Exception as e:
            err_msg = "".join(traceback.format_exception(None, e, e.__traceback__))
            logger.error(f"Job {job_id} failed: {e}")
            self.queue.update_status(job_id, 'failed', error=str(e))
