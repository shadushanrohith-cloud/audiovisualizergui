"""Tracks database (dbt = database tracks).

Saves every uploaded track. Files live in your user folder:
    VOXY/tracks.db     the database
    VOXY/tracks/       copies of the uploaded audio files
"""
import os
import sqlite3
from contextlib import closing
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
TRACKS_DIR = os.path.join(APP_DIR, "tracks")
TRACKS_DB = os.path.join(APP_DIR, "tracks.db")


def _connect():
    conn = sqlite3.connect(TRACKS_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    os.makedirs(TRACKS_DIR, exist_ok=True)
    with closing(_connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                size_bytes INTEGER,
                added_at TEXT NOT NULL
            )""")


def add_track(title, file_path, size_bytes):
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO tracks (title, file_path, size_bytes, added_at) VALUES (?, ?, ?, ?)",
            (title, file_path, size_bytes, datetime.now().strftime("%Y-%m-%d %H:%M")))
        return cur.lastrowid


def list_tracks():
    with closing(_connect()) as conn:
        return conn.execute("SELECT * FROM tracks ORDER BY id DESC").fetchall()


def delete_track(track_id):
    with closing(_connect()) as conn, conn:
        row = conn.execute("SELECT file_path FROM tracks WHERE id = ?", (track_id,)).fetchone()
        conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))
    if row and os.path.exists(row["file_path"]):
        os.remove(row["file_path"])