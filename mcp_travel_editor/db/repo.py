import sqlite3
import json
import time
from typing import List, Optional, Dict, Any, Tuple
from pathlib import Path

class Repository:
    def __init__(self, db_path: str = "travel_editor.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        # Load schema
        schema_path = Path(__file__).parent / "schema.sql"
        if not schema_path.exists():
             # Fallback if running from a different context where __file__ might be weird,
             # but usually this works.
             pass

        with open(schema_path, "r") as f:
            schema = f.read()

        with self._get_conn() as conn:
            conn.executescript(schema)

    # --- Assets ---
    def get_asset(self, asset_id: str) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM assets WHERE asset_id = ?", (asset_id,)).fetchone()
            return dict(row) if row else None

    def get_asset_by_path(self, abs_path: str) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM assets WHERE abs_path = ?", (abs_path,)).fetchone()
            return dict(row) if row else None

    def list_assets(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
         with self._get_conn() as conn:
            if status:
                rows = conn.execute("SELECT * FROM assets WHERE status = ?", (status,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM assets").fetchall()
            return [dict(r) for r in rows]

    def upsert_asset(self, asset: Dict[str, Any]):
        keys = ["asset_id", "type", "abs_path", "created_ts", "gps_lat", "gps_lon", "duration_sec", "parent_asset_id", "status"]
        vals = [asset.get(k) for k in keys]

        query = f"""
        INSERT INTO assets ({', '.join(keys)})
        VALUES ({', '.join(['?']*len(keys))})
        ON CONFLICT(asset_id) DO UPDATE SET
            type=excluded.type,
            abs_path=excluded.abs_path,
            created_ts=excluded.created_ts,
            gps_lat=excluded.gps_lat,
            gps_lon=excluded.gps_lon,
            duration_sec=excluded.duration_sec,
            parent_asset_id=excluded.parent_asset_id,
            status=excluded.status
        """
        with self._get_conn() as conn:
            conn.execute(query, vals)

    def update_asset_status(self, asset_id: str, status: str):
        with self._get_conn() as conn:
            conn.execute("UPDATE assets SET status = ? WHERE asset_id = ?", (status, asset_id))

    # --- Features ---
    def save_features(self, asset_id: str, features: Dict[str, Any]):
        # features dict: quality, tags_json, faces_json, caption, embedding_blob
        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO image_features (asset_id, quality, tags_json, faces_json, caption, embedding_blob)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                asset_id,
                features.get("quality"),
                features.get("tags_json"),
                features.get("faces_json"),
                features.get("caption"),
                features.get("embedding_blob")
            ))

    def get_features(self, asset_id: str) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM image_features WHERE asset_id = ?", (asset_id,)).fetchone()
            return dict(row) if row else None

    # --- Jobs ---
    def create_job(self, job_id: str, job_type: str, payload: Dict[str, Any]):
        now = time.time()
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO jobs (job_id, job_type, payload_json, status, created_at, updated_at)
                VALUES (?, ?, ?, 'queued', ?, ?)
            """, (job_id, job_type, json.dumps(payload), now, now))

    def get_next_job(self) -> Optional[Dict[str, Any]]:
        # Simple FIFO
        with self._get_conn() as conn:
            # We need to lock or atomically update, but for SQLite simple usage:
            # Find one queued
            row = conn.execute("SELECT * FROM jobs WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1").fetchone()
            if not row:
                return None
            job = dict(row)
            return job

    def update_job(self, job_id: str, status: str, progress: float = 0.0, error: str = None):
        now = time.time()
        with self._get_conn() as conn:
            conn.execute("""
                UPDATE jobs SET status = ?, progress = ?, error = ?, updated_at = ? WHERE job_id = ?
            """, (status, progress, error, now, job_id))

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            return dict(row) if row else None

    # --- Events ---
    def clear_events_for_date(self, start_ts: float, end_ts: float):
         with self._get_conn() as conn:
            # Find events in range
            events = conn.execute("SELECT event_id FROM events WHERE ts_start >= ? AND ts_start < ?", (start_ts, end_ts)).fetchall()
            event_ids = [e[0] for e in events]
            if not event_ids:
                return

            # Delete linked assets
            placeholders = ','.join(['?']*len(event_ids))
            conn.execute(f"DELETE FROM event_assets WHERE event_id IN ({placeholders})", event_ids)
            conn.execute(f"DELETE FROM events WHERE event_id IN ({placeholders})", event_ids)

    def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM events WHERE event_id = ?", (event_id,)).fetchone()
            return dict(row) if row else None

    def create_event(self, event_id: str, ts_start: float, ts_end: float, stats: Dict[str, Any]):
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO events (event_id, ts_start, ts_end, stats_json)
                VALUES (?, ?, ?, ?)
            """, (event_id, ts_start, ts_end, json.dumps(stats)))

    def add_asset_to_event(self, event_id: str, asset_id: str, rank_score: float = 0.0):
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO event_assets (event_id, asset_id, rank_score)
                VALUES (?, ?, ?)
            """, (event_id, asset_id, rank_score))

    def get_events_range(self, start_ts: float, end_ts: float) -> List[Dict[str, Any]]:
        with self._get_conn() as conn:
            rows = conn.execute("SELECT * FROM events WHERE ts_start >= ? AND ts_start < ? ORDER BY ts_start", (start_ts, end_ts)).fetchall()
            return [dict(r) for r in rows]

    def get_event_assets(self, event_id: str) -> List[Dict[str, Any]]:
        # Returns asset details joined
        query = """
            SELECT a.*, ea.rank_score
            FROM event_assets ea
            JOIN assets a ON ea.asset_id = a.asset_id
            WHERE ea.event_id = ?
            ORDER BY a.created_ts
        """
        with self._get_conn() as conn:
            rows = conn.execute(query, (event_id,)).fetchall()
            return [dict(r) for r in rows]
