import os
import time
import json
import logging
from datetime import datetime
from mcp_travel_editor.server import ingest_assets, analyze_assets, build_events, summarize_for_llm, validate_videoplan, job_status, repo, queue

# Configure logging
logging.basicConfig(level=logging.INFO)

def run_test_flow():
    test_dir = os.path.abspath("test_data")
    if not os.path.exists(test_dir):
        print("Run generate_test_assets.py first")
        return

    print("--- 1. Ingest Assets ---")
    files = [os.path.join(test_dir, f) for f in os.listdir(test_dir) if f.endswith(('.jpg', '.mp4'))]
    res = ingest_assets(files)
    print(f"Ingested {len(res['asset_ids'])} assets")

    print("--- 2. Analyze Assets ---")
    # Wait for worker to process queue
    # Check queue status
    print("Waiting for analysis...")
    max_wait = 30
    for i in range(max_wait):
        pending = repo.get_next_job() # If it returns None, queue is empty? No, get_next_job finds queued ones.
        # But worker picks them up.
        # We can count pending jobs
        # Or check asset status
        assets = repo.list_assets()
        analyzed = [a for a in assets if a['status'] in ['analyzed', 'failed']]
        if len(analyzed) == len(assets):
            print(f"All {len(assets)} assets analyzed.")
            break
        time.sleep(1)

    # Verify features exist
    features = repo.get_features(res['asset_ids'][0])
    if features:
        print(f"Sample features: quality={features['quality']}, tags={features['tags_json']}")
    else:
        print("Warning: No features found for first asset")

    print("--- 3. Build Events ---")
    # Get date from first asset
    first_asset = repo.get_asset(res['asset_ids'][0])
    ts = first_asset['created_ts']
    date_str = datetime.fromtimestamp(ts).strftime('%Y-%m-%d')
    print(f"Building events for {date_str}")

    events = build_events(date_str, time_gap_min=30)
    print(f"Events: {events['stats']}")
    event_ids = events['event_ids']

    print("--- 4. Summarize for LLM ---")
    summary = summarize_for_llm(event_ids)
    print("Summary Generated:")
    print(json.dumps(summary, indent=2)[:500] + "...") # print snippet

    print("--- 5. Validate Video Plan ---")
    # Create a dummy plan using one of the assets
    if event_ids:
        # Get an asset from first event
        evt_assets = repo.get_event_assets(event_ids[0])
        if evt_assets:
            aid = evt_assets[0]['asset_id']
            # Create plan
            plan = {
                "title": "My Trip",
                "shots": [
                    {
                        "asset_id": aid,
                        "start_sec": 0.0,
                        "end_sec": 3.0,
                        "text_overlay": "Hello"
                    }
                ]
            }

            val = validate_videoplan(json.dumps(plan))
            print(f"Validation Result: {val}")
            assert val['ok'] == True

            # Test invalid plan
            plan['shots'][0]['end_sec'] = -1.0
            val_fail = validate_videoplan(json.dumps(plan))
            print(f"Invalid Plan Result: {val_fail}")
            assert val_fail['ok'] == False

    print("Test Flow Complete")

if __name__ == "__main__":
    run_test_flow()
