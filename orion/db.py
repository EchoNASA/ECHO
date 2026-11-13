import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scenes(
  id INTEGER PRIMARY KEY, product_id TEXT UNIQUE NOT NULL, sensor TEXT NOT NULL,
  family TEXT NOT NULL, modality TEXT NOT NULL CHECK (modality IN ('optical', 'sar')),
  native_res_m REAL NOT NULL, orbit TEXT, radiometry TEXT,
  acq_time TEXT NOT NULL, crs TEXT NOT NULL, sun_elev REAL, sun_az REAL, view_zenith REAL,
  cloud_pct REAL, bands TEXT NOT NULL, cog_path TEXT NOT NULL, qa_path TEXT NOT NULL,
  source_sha256 TEXT NOT NULL, ingested_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tiles(
  id INTEGER PRIMARY KEY, scene_id INTEGER NOT NULL REFERENCES scenes(id), cell TEXT NOT NULL,
  px_row INTEGER NOT NULL, px_col INTEGER NOT NULL,
  minx REAL NOT NULL, miny REAL NOT NULL, maxx REAL NOT NULL, maxy REAL NOT NULL,
  valid_frac REAL NOT NULL, embedded INTEGER NOT NULL DEFAULT 0, cluster INTEGER,
  UNIQUE(scene_id, cell));
CREATE INDEX IF NOT EXISTS tiles_cell ON tiles(cell);
CREATE VIRTUAL TABLE IF NOT EXISTS tiles_rtree USING rtree(id, minx, maxx, miny, maxy);
CREATE TABLE IF NOT EXISTS candidates(
  id INTEGER PRIMARY KEY, cell TEXT NOT NULL,
  scene_before INTEGER NOT NULL REFERENCES scenes(id), scene_after INTEGER NOT NULL REFERENCES scenes(id),
  geom TEXT NOT NULL, minx REAL NOT NULL, miny REAL NOT NULL, maxx REAL NOT NULL, maxy REAL NOT NULL,
  area_m2 REAL NOT NULL, change_type TEXT, event TEXT, earliest_date TEXT,
  stage_a REAL, stage_b REAL, confidence REAL NOT NULL,
  features TEXT NOT NULL, flags TEXT NOT NULL, history TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending', embedded INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS judgements(
  id INTEGER PRIMARY KEY, query TEXT NOT NULL, cell TEXT NOT NULL, relevant INTEGER NOT NULL,
  analyst TEXT NOT NULL, ts TEXT NOT NULL, UNIQUE(query, cell, analyst));
CREATE TABLE IF NOT EXISTS ledger(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, action TEXT NOT NULL, analyst TEXT NOT NULL,
  candidate_id INTEGER, payload TEXT NOT NULL, prev_hash TEXT NOT NULL, hash TEXT NOT NULL);
"""


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
