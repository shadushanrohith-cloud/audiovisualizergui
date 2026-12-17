"""Visuals database (dbv = database visuals).

Saves every generated visual. Files live in your user folder:
    VOXY/visuals.db    the database
    VOXY/visuals/      the generated videos and preview images
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
VISUALS_DIR = os.path.join(APP_DIR, "visuals")
VISUALS_DB = os.path.join(APP_DIR, "visuals.db")


def _connect():
    conn = sqlite3.connect(VISUALS_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    os.makedirs(VISUALS_DIR, exist_ok=True)
    with closing(_connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS visuals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id INTEGER,
                track_title TEXT,
                theme TEXT,
                mood TEXT,
                style TEXT,
                notes TEXT,
                image_path TEXT,
                created_at TEXT NOT NULL
            )""")
        have = {r["name"] for r in conn.execute("PRAGMA table_info(visuals)")}
        for column in ("video_path", "analysis"):
            if column not in have:
                conn.execute(f"ALTER TABLE visuals ADD COLUMN {column} TEXT")


def add_visual(track_id, track_title, theme, mood, style, notes,
               image_path=None, video_path=None, analysis=None):
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            """INSERT INTO visuals
               (track_id, track_title, theme, mood, style, notes,
                image_path, created_at, video_path, analysis)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (track_id, track_title, theme, mood, style, notes,
             image_path or "", datetime.now().strftime("%Y-%m-%d %H:%M"),
             video_path, json.dumps(analysis or {}, default=str)))
        return cur.lastrowid


def list_visuals():
    with closing(_connect()) as conn:
        return conn.execute("SELECT * FROM visuals ORDER BY id DESC").fetchall()


def delete_visual(visual_id):
    with closing(_connect()) as conn, conn:
        row = conn.execute(
            "SELECT image_path, video_path FROM visuals WHERE id = ?", (visual_id,)).fetchone()
        conn.execute("DELETE FROM visuals WHERE id = ?", (visual_id,))
    if row:
        for path in (row["image_path"], row["video_path"]):
            if path and os.path.exists(path):
                os.remove(path)