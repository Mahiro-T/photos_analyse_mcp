import os
import time
from typing import List, Dict, Any
from mcp_travel_editor.db.repo import Repository
from mcp_travel_editor.analyzers.exif import analyze_file_metadata

def ingest_assets(repo: Repository, paths: List[str], type_hint: str = 'auto') -> Dict[str, Any]:
    asset_ids = []
    jobs = []

    for path in paths:
        # 1. Validate Path
        if not os.path.isabs(path):
            # strict check: must be absolute
            print(f"Skipping relative path: {path}")
            continue

        if not os.path.exists(path):
            print(f"Skipping non-existent path: {path}")
            continue

        real_path = os.path.realpath(path)

        # 2. Check if already exists
        existing = repo.get_asset_by_path(real_path)
        if existing:
            asset_ids.append(existing['asset_id'])
            continue

        # 3. Initial Metadata (fast)
        meta = analyze_file_metadata(real_path)

        # Override type if hinted
        if type_hint != 'auto':
            meta['type'] = type_hint

        # 4. Create Asset ID (simple hash or uuid)
        import hashlib
        # simple hash of path
        asset_id = hashlib.md5(real_path.encode('utf-8')).hexdigest()

        asset = {
            "asset_id": asset_id,
            "type": meta.get('type', 'unknown'),
            "abs_path": real_path,
            "created_ts": meta.get('created_ts', time.time()),
            "gps_lat": meta.get('gps_lat'),
            "gps_lon": meta.get('gps_lon'),
            "duration_sec": meta.get('duration_sec', 0.0),
            "parent_asset_id": None,
            "status": "ingested"
        }

        repo.upsert_asset(asset)
        asset_ids.append(asset_id)

        # 5. Enqueue Analysis Job
        # We can queue one job per asset, or batch them. One per asset is easier to track.
        job_id = f"analyze_{asset_id}_{int(time.time())}"
        repo.create_job(job_id, "analyze_asset", {"asset_id": asset_id})
        jobs.append(job_id)

    return {
        "asset_ids": asset_ids,
        "enqueued_jobs": jobs
    }
