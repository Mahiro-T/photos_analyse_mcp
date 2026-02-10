import logging
import json
import os
import time
from typing import List, Dict, Any, Optional
from mcp.server.fastmcp import FastMCP

from mcp_travel_editor.db.repo import Repository
from mcp_travel_editor.jobs.queue import JobQueue
from mcp_travel_editor.jobs.worker import Worker
from mcp_travel_editor.analyzers.exif import analyze_file_metadata
from mcp_travel_editor.analyzers.video_shot import get_video_shots
from mcp_travel_editor.analyzers.image_embed import get_image_embedding
from mcp_travel_editor.analyzers.image_tags import get_image_tags
from mcp_travel_editor.pipeline.ingest import ingest_assets as pipe_ingest
from mcp_travel_editor.pipeline.build_events import build_events as pipe_build
from mcp_travel_editor.pipeline.select_keyframes import select_keyframes_for_events
from mcp_travel_editor.pipeline.summarize_events import summarize_events as pipe_summarize
from mcp_travel_editor.pipeline.validate_plan import validate_videoplan as pipe_validate

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_travel_editor")

# Initialize MCP
mcp = FastMCP("TravelEditor")

# Global State
DB_PATH = os.environ.get("MCP_DB_PATH", "travel_editor.db")
repo = Repository(DB_PATH)
queue = JobQueue(repo)
worker = Worker(queue)

# Job Handlers
def handle_analyze_asset(job_id: str, payload: Dict[str, Any]):
    asset_id = payload.get("asset_id")
    if not asset_id:
        return

    asset = repo.get_asset(asset_id)
    if not asset:
        return

    path = asset['abs_path']
    # 1. Basic Metadata (already done in ingest, but refine?)
    # 2. Features
    features = {
        "quality": 0.5, # default
        "tags_json": "[]",
        "faces_json": "[]",
        "caption": None,
        "embedding_blob": None
    }

    try:
        if asset['type'] == 'photo':
            # Embed
            emb = get_image_embedding(path)
            # Tags
            tags = get_image_tags(path)

            features['embedding_blob'] = emb.tobytes()
            features['tags_json'] = json.dumps(tags)
            features['quality'] = 0.8 # TODO: implement quality score

        elif asset['type'] == 'video':
            # Shot detection
            shots = get_video_shots(path)
            # Store shots as child assets?
            # Or just store shots list in metadata?
            # The schema has 'shot' type assets.
            # So we should create new assets for shots.

            for i, (start, end) in enumerate(shots):
                shot_id = f"{asset_id}_shot_{i:03d}"
                shot_asset = {
                    "asset_id": shot_id,
                    "type": "shot",
                    "abs_path": path, # same path
                    "created_ts": asset['created_ts'] + start,
                    "gps_lat": asset['gps_lat'],
                    "gps_lon": asset['gps_lon'],
                    "duration_sec": end - start,
                    "parent_asset_id": asset_id,
                    "status": "analyzed"
                }
                repo.upsert_asset(shot_asset)

                # Analyze shot keyframe?
                # Extract middle frame and analyze (embedding/tags)
                # For now skip to save time/complexity in sandbox
                pass

        repo.save_features(asset_id, features)
        repo.update_asset_status(asset_id, "analyzed")

    except Exception as e:
        logger.error(f"Analysis failed for {asset_id}: {e}")
        repo.update_asset_status(asset_id, "failed")
        raise e

# Register Handlers & Start Worker
worker.register_handler("analyze_asset", handle_analyze_asset)
worker.start_background()

# --- MCP Tools ---

@mcp.tool()
def ingest_assets(paths: List[str], type_hint: str = "auto") -> Dict[str, Any]:
    """Register assets from absolute paths and start analysis."""
    result = pipe_ingest(repo, paths, type_hint)
    return result

@mcp.tool()
def analyze_assets(asset_ids: List[str] = None) -> Dict[str, Any]:
    """Trigger analysis for assets. If no IDs provided, analyzes all unanalyzed."""
    if not asset_ids:
        # Find unanalyzed
        assets = repo.list_assets(status="ingested")
        asset_ids = [a['asset_id'] for a in assets]

    enqueued = []
    for aid in asset_ids:
        jid = queue.enqueue("analyze_asset", {"asset_id": aid})
        enqueued.append(jid)

    return {"enqueued_jobs": enqueued, "count": len(enqueued)}

@mcp.tool()
def job_status(job_id: str) -> Dict[str, Any]:
    """Get status of a background job."""
    job = repo.get_job(job_id)
    if not job:
        return {"error": "Job not found"}
    return {
        "status": job['status'],
        "progress": job['progress'],
        "error": job['error']
    }

@mcp.tool()
def build_events(date: str, time_gap_min: int = 60) -> Dict[str, Any]:
    """Group assets into events based on time gap."""
    return pipe_build(repo, date, time_gap_min)

@mcp.tool()
def select_keyframes(event_ids: List[str], per_event: int = 5) -> Dict[str, Any]:
    """Select representative assets for events."""
    return select_keyframes_for_events(repo, event_ids, per_event)

@mcp.tool()
def summarize_for_llm(event_ids: List[str], max_assets_per_event: int = 10) -> Dict[str, Any]:
    """Generate minimal JSON summary for LLM input."""
    return pipe_summarize(repo, event_ids, max_assets_per_event)

@mcp.tool()
def validate_videoplan(plan_json: str) -> Dict[str, Any]:
    """Validate a video plan JSON against assets and constraints."""
    try:
        plan = json.loads(plan_json)
        return pipe_validate(repo, plan)
    except json.JSONDecodeError:
        return {"ok": False, "errors": ["Invalid JSON string"]}

if __name__ == "__main__":
    # If run directly, start stdio server
    mcp.run()
