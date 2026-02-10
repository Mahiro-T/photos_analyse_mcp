from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict, Union

class Asset(BaseModel):
    asset_id: str
    type: str  # 'photo', 'video', 'shot'
    abs_path: str
    created_ts: float
    gps_lat: Optional[float] = None
    gps_lon: Optional[float] = None
    duration_sec: float = 0.0
    parent_asset_id: Optional[str] = None
    status: str = 'ingested'

class AssetFeatures(BaseModel):
    quality: float = 0.0
    tags: List[str] = []
    faces: List[Dict[str, Any]] = []
    caption: Optional[str] = None
    embedding: Optional[List[float]] = None

class EventStats(BaseModel):
    asset_count: int
    duration_total: float
    tags_count: Dict[str, int] = {}

class Event(BaseModel):
    event_id: str
    ts_start: float
    ts_end: float
    location_hint: Optional[str] = None
    stats: EventStats
    assets: List[Dict[str, Any]] = [] # minimal asset info

class Job(BaseModel):
    job_id: str
    job_type: str
    payload: Dict[str, Any]
    status: str
    progress: float
    error: Optional[str] = None

class VideoPlanShot(BaseModel):
    asset_id: str
    start_sec: float = 0.0
    end_sec: float = 0.0
    text_overlay: Optional[str] = None
    voiceover: Optional[str] = None

class VideoPlan(BaseModel):
    title: str
    shots: List[VideoPlanShot]
    bgm_mood: Optional[str] = None
