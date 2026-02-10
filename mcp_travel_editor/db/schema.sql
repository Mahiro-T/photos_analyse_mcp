CREATE TABLE IF NOT EXISTS assets (
    asset_id TEXT PRIMARY KEY,
    type TEXT NOT NULL, -- 'photo', 'video', 'shot'
    abs_path TEXT, -- Not UNIQUE because shots share path
    created_ts REAL,
    gps_lat REAL,
    gps_lon REAL,
    duration_sec REAL,
    parent_asset_id TEXT, -- for shots
    status TEXT DEFAULT 'ingested', -- 'ingested', 'analyzed', 'failed'
    FOREIGN KEY(parent_asset_id) REFERENCES assets(asset_id)
);

CREATE TABLE IF NOT EXISTS image_features (
    asset_id TEXT PRIMARY KEY,
    quality REAL,
    tags_json TEXT,
    faces_json TEXT,
    caption TEXT,
    embedding_blob BLOB,
    FOREIGN KEY(asset_id) REFERENCES assets(asset_id)
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    ts_start REAL,
    ts_end REAL,
    location_hint TEXT,
    stats_json TEXT
);

CREATE TABLE IF NOT EXISTS event_assets (
    event_id TEXT,
    asset_id TEXT,
    rank_score REAL,
    PRIMARY KEY (event_id, asset_id),
    FOREIGN KEY(event_id) REFERENCES events(event_id),
    FOREIGN KEY(asset_id) REFERENCES assets(asset_id)
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    job_type TEXT,
    payload_json TEXT,
    status TEXT, -- 'queued', 'running', 'done', 'failed'
    progress REAL DEFAULT 0.0,
    error TEXT,
    created_at REAL,
    updated_at REAL
);
