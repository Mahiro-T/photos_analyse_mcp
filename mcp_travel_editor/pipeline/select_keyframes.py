import random
from typing import List, Dict, Any
from mcp_travel_editor.db.repo import Repository

def select_keyframes(repo: Repository, event_id: str, count: int = 5) -> List[Dict[str, Any]]:
    # Get all assets for the event
    assets = repo.get_event_assets(event_id)
    if not assets:
        return []

    # Get features for quality score
    scored_assets = []
    for asset in assets:
        features = repo.get_features(asset['asset_id'])
        quality = features.get('quality', 0.5) if features else 0.5
        # If video, maybe prefer longer ones? Or shorter shots?
        # For now simple quality check
        scored_assets.append((quality, asset))

    # Sort by quality desc
    scored_assets.sort(key=lambda x: x[0], reverse=True)

    # Pick top N
    selected = [item[1] for item in scored_assets[:count]]

    # Sort by time to keep narrative
    selected.sort(key=lambda x: x['created_ts'])

    return selected

def select_keyframes_for_events(repo: Repository, event_ids: List[str], per_event: int = 5):
    result = {}
    for eid in event_ids:
        keyframes = select_keyframes(repo, eid, count=per_event)
        result[eid] = [k['asset_id'] for k in keyframes]
    return result
