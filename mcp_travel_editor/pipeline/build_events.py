import datetime
import time
from typing import List, Dict, Any, Optional
from mcp_travel_editor.db.repo import Repository

def build_events(repo: Repository, date_str: str, time_gap_min: int = 60, min_assets: int = 8) -> Dict[str, Any]:
    # 1. Parse date and get assets
    try:
        target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        start_ts = target_date.timestamp()
        end_ts = (target_date + datetime.timedelta(days=1)).timestamp()
    except ValueError:
        return {"error": "Invalid date format"}

    assets = repo.list_assets() # Need to list all, or filter by date?
    # Filtering inside list_assets by created_ts is better
    # But repo.list_assets currently lists all.
    # We can filter in python for now.

    day_assets = [a for a in assets if start_ts <= a['created_ts'] < end_ts]

    if not day_assets:
        return {"event_ids": [], "stats": {"total_assets": 0}}

    # Sort by time
    day_assets.sort(key=lambda x: x['created_ts'])

    # 2. Group by time gap
    events = []
    current_event = []
    last_ts = -1

    gap_sec = time_gap_min * 60

    for asset in day_assets:
        ts = asset['created_ts']
        if last_ts < 0:
            current_event.append(asset)
        else:
            if ts - last_ts > gap_sec:
                events.append(current_event)
                current_event = [asset]
            else:
                current_event.append(asset)
        last_ts = ts

    if current_event:
        events.append(current_event)

    # 3. Create Event Objects
    event_ids = []

    # Clear existing events for this day?
    repo.clear_events_for_date(start_ts, end_ts)

    count_absorbed = 0
    count_events = 0

    for i, group in enumerate(events):
        if len(group) < min_assets:
            # Maybe merge with nearest? Or drop? Or keep as small event?
            # For now, just keep.
            pass

        # Calculate stats
        ts_start = group[0]['created_ts']
        ts_end = group[-1]['created_ts']
        duration = ts_end - ts_start

        # Determine location hint (use first non-null GPS, or center?)
        lat = next((a['gps_lat'] for a in group if a['gps_lat']), None)
        lon = next((a['gps_lon'] for a in group if a['gps_lon']), None)
        loc_hint = f"{lat},{lon}" if lat and lon else None

        # Create Event
        event_id = f"evt_{date_str.replace('-','')}_{i:02d}"
        stats = {
            "asset_count": len(group),
            "duration_total": duration,
            "tags_count": {} # populate later
        }

        repo.create_event(event_id, ts_start, ts_end, stats)

        # Link Assets
        for j, asset in enumerate(group):
            # Rank score: simple heuristic (middle is better? quality?)
            # Default 0.5
            rank = 0.5
            repo.add_asset_to_event(event_id, asset['asset_id'], rank)

        event_ids.append(event_id)
        count_events += 1
        count_absorbed += len(group)

    return {
        "event_ids": event_ids,
        "stats": {
            "total_events": count_events,
            "total_assets": count_absorbed
        }
    }
