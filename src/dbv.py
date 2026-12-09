"""Two SQLite databases: one for tracks, one for generated visuals.

Everything lives in a folder called VOXY inside the user's home folder:
    VOXY/tracks.db      VOXY/tracks/   (copies of the uploaded audio files)
    VOXY/visuals.db     VOXY/visuals/  (generated images)
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
TRACKS_DIR = os.path.join(APP_DIR, "tracks")
VISUALS_DIR = os.path.join(APP_DIR, "visuals")
TRACKS_DB = os.path.join(APP_DIR, "tracks.db")
VISUALS_DB = os.path.join(APP_DIR, "visuals.db")


def _connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    for folder in (APP_DIR, TRACKS_DIR, VISUALS_DIR):
        os.makedirs(folder, exist_ok=True)

    with closing(_connect(TRACKS_DB)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                size_bytes INTEGER,
                added_at TEXT NOT NULL
            )""")

    with closing(_connect(VISUALS_DB)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS visuals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id INTEGER,
                track_title TEXT,
                theme TEXT,
                mood TEXT,
                style TEXT,
                notes TEXT,
                image_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            )""")
        # Older databases: add the columns used by the ML pipeline
        have = {r["name"] for r in conn.execute("PRAGMA table_info(visuals)")}
        for column in ("video_path", "analysis"):
            if column not in have:
                conn.execute(f"ALTER TABLE visuals ADD COLUMN {column} TEXT")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------- tracks ----------------

def add_track(title, file_path, size_bytes):
    with closing(_connect(TRACKS_DB)) as conn, conn:
        cur = conn.execute(
            "INSERT INTO tracks (title, file_path, size_bytes, added_at) VALUES (?, ?, ?, ?)",
            (title, file_path, size_bytes, _now()))
        return cur.lastrowid


def list_tracks():
    with closing(_connect(TRACKS_DB)) as conn:
        return conn.execute("SELECT * FROM tracks ORDER BY id DESC").fetchall()


def delete_track(track_id):
    with closing(_connect(TRACKS_DB)) as conn, conn:
        row = conn.execute("SELECT file_path FROM tracks WHERE id = ?", (track_id,)).fetchone()
        conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))
    if row and os.path.exists(row["file_path"]):
        os.remove(row["file_path"])


# ---------------- visuals ----------------

def add_visual(track_id, track_title, theme, mood, style, notes, image_path,
               video_path=None, analysis=None):
    with closing(_connect(VISUALS_DB)) as conn, conn:
        cur = conn.execute(
            """INSERT INTO visuals
               (track_id, track_title, theme, mood, style, notes, image_path,
                created_at, video_path, analysis)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (track_id, track_title, theme, mood, style, notes, image_path, _now(),
             video_path, json.dumps(analysis or {}, default=str)))
        return cur.lastrowid


def list_visuals():
    with closing(_connect(VISUALS_DB)) as conn:
        return conn.execute("SELECT * FROM visuals ORDER BY id DESC").fetchall()


def delete_visual(visual_id):
    with closing(_connect(VISUALS_DB)) as conn, conn:
        row = conn.execute(
            "SELECT image_path, video_path FROM visuals WHERE id = ?", (visual_id,)).fetchone()
        conn.execute("DELETE FROM visuals WHERE id = ?", (visual_id,))
    if row:
        for path in (row["image_path"], row["video_path"]):
            if path and os.path.exists(path):
                os.remove(path)