import json
from typing import Dict, Any, List
from mcp_travel_editor.db.repo import Repository
from mcp_travel_editor.contracts.types import VideoPlan

def validate_videoplan(repo: Repository, plan_json: Dict[str, Any], constraints: Dict[str, Any] = None) -> Dict[str, Any]:
    errors = []

    # 1. Parse Schema
    try:
        plan = VideoPlan(**plan_json)
    except Exception as e:
        return {"ok": False, "errors": [f"Schema validation failed: {str(e)}"]}

    total_duration = 0.0

    for shot in plan.shots:
        asset = repo.get_asset(shot.asset_id)
        if not asset:
            errors.append(f"Asset {shot.asset_id} not found")
            continue

        # Check type
        if asset['type'] == 'photo':
            # Photo duration is virtual, usually handled by editing template
            # But plan might specify duration
            duration = shot.end_sec - shot.start_sec
            if duration <= 0:
                errors.append(f"Shot {shot.asset_id} duration must be positive")
            total_duration += duration

        elif asset['type'] in ['video', 'shot']:
            video_dur = asset['duration_sec']
            if shot.start_sec < 0 or shot.end_sec > video_dur:
                errors.append(f"Shot {shot.asset_id} time range {shot.start_sec}-{shot.end_sec} out of bounds (0-{video_dur})")

            if shot.end_sec <= shot.start_sec:
                errors.append(f"Shot {shot.asset_id} end time before start time")

            total_duration += (shot.end_sec - shot.start_sec)

    # Check constraints
    if constraints:
        max_dur = constraints.get('max_total_duration')
        if max_dur and total_duration > max_dur:
            errors.append(f"Total duration {total_duration} exceeds limit {max_dur}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "total_duration": total_duration
    }
