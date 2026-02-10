import json
from typing import List, Dict, Any, Optional
from mcp_travel_editor.db.repo import Repository

def summarize_events(repo: Repository, event_ids: List[str], max_assets: int = 10, fields: List[str] = None) -> Dict[str, Any]:
    summaries = []

    trip_start = float('inf')
    trip_end = float('-inf')
    total_assets = 0

    if not fields:
        fields = ['tags', 'caption', 'ts', 'quality']

    for eid in event_ids:
        event = repo.get_event(eid)
        if not event:
            continue

        # Update trip range
        trip_start = min(trip_start, event['ts_start'])
        trip_end = max(trip_end, event['ts_end'])

        # Get assets
        # Use simple selection strategy: quality based top N
        # We need to fetch features to select based on quality
        all_assets = repo.get_event_assets(eid)
        total_assets += len(all_assets)

        # Fetch features for all to sort
        assets_with_features = []
        for asset in all_assets:
            feats = repo.get_features(asset['asset_id'])
            q = feats.get('quality', 0.5) if feats else 0.5
            assets_with_features.append((q, asset, feats))

        # Sort by quality desc
        assets_with_features.sort(key=lambda x: x[0], reverse=True)

        # Pick top N
        selected_items = assets_with_features[:max_assets]

        # Sort by time again for narrative flow
        selected_items.sort(key=lambda x: x[1]['created_ts'])

        asset_summaries = []
        event_tags_agg = {}

        for _, asset, feats in selected_items:
            summary = {
                "id": asset['asset_id'],
                "type": asset['type']
            }
            if 'ts' in fields:
                summary['ts'] = asset['created_ts']
            if 'quality' in fields:
                summary['q'] = round(feats.get('quality', 0.0), 2) if feats else 0.5

            if feats:
                if 'tags' in fields:
                    tags_json = feats.get('tags_json')
                    tags = json.loads(tags_json) if tags_json else []
                    summary['tags'] = tags[:5] # limit tags per asset
                    for t in tags:
                        event_tags_agg[t] = event_tags_agg.get(t, 0) + 1

                if 'caption' in fields:
                    summary['caption'] = feats.get('caption')

            asset_summaries.append(summary)

        # Event Level Summary
        top_tags = sorted(event_tags_agg.items(), key=lambda x: x[1], reverse=True)[:5]

        event_summary = {
            "event_id": eid,
            "time_range": [event['ts_start'], event['ts_end']],
            "location": event['location_hint'],
            "top_tags": [t[0] for t in top_tags],
            "assets": asset_summaries
        }
        summaries.append(event_summary)

    return {
        "trip_meta": {
            "start": trip_start if trip_start != float('inf') else 0,
            "end": trip_end if trip_end != float('-inf') else 0,
            "total_events": len(summaries),
            "total_assets_processed": total_assets
        },
        "events": summaries
    }
