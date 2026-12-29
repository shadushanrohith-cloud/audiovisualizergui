"""Tracks database (dbt = database tracks).

Stores tracks separately for each logged-in user.
Database: VOXY/tracks.db
User audio folders: VOXY/users/<user_id>/tracks/
"""

import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
USERS_DIR = os.path.join(APP_DIR, "users")
TRACKS_DB = os.path.join(APP_DIR, "tracks.db")


def _connect():
    os.makedirs(APP_DIR, exist_ok=True)

    conn = sqlite3.connect(TRACKS_DB)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize_user(user):
    """Return a normalized user email."""
    if not user or not isinstance(user, str):
        return None

    user = user.strip().lower()

    return user if user else None


def get_user_tracks_dir(user):
    """Get the audio folder belonging to one user."""
    user = _normalize_user(user)

    if user is None:
        raise ValueError("A valid logged-in user is required.")

    # Create a filesystem-safe folder name.
    safe_user = re.sub(r"[^a-zA-Z0-9_.-]", "_", user)

    user_tracks_dir = os.path.join(
        USERS_DIR,
        safe_user,
        "tracks"
    )

    os.makedirs(user_tracks_dir, exist_ok=True)

    return user_tracks_dir


def init():
    """Create the tracks table and migrate older databases."""

    os.makedirs(APP_DIR, exist_ok=True)

    with closing(_connect()) as conn, conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                size_bytes INTEGER,
                added_at TEXT NOT NULL,
                user TEXT
            )
        """)

        # Migration for existing databases.
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(tracks)"
            ).fetchall()
        }

        if "user" not in columns:
            conn.execute(
                "ALTER TABLE tracks ADD COLUMN user TEXT"
            )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tracks_user
            ON tracks(user)
        """)


def add_track(title, file_path, size_bytes, user):
    """Add a track owned by the logged-in user."""

    user = _normalize_user(user)

    if user is None:
        raise ValueError("A valid logged-in user is required.")

    with closing(_connect()) as conn, conn:

        cur = conn.execute("""
            INSERT INTO tracks
            (title, file_path, size_bytes, added_at, user)
            VALUES (?, ?, ?, ?, ?)
        """, (
            title,
            file_path,
            size_bytes,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            user
        ))

        return cur.lastrowid


def list_tracks(user):
    """Return only tracks belonging to the requested user."""

    user = _normalize_user(user)

    if user is None:
        return []

    with closing(_connect()) as conn:

        return conn.execute("""
            SELECT *
            FROM tracks
            WHERE user = ?
            ORDER BY id DESC
        """, (user,)).fetchall()


def delete_track(track_id, user):
    """Delete a track only if it belongs to the requested user."""

    user = _normalize_user(user)

    if user is None:
        return False

    file_path = None

    with closing(_connect()) as conn, conn:

        row = conn.execute("""
            SELECT file_path
            FROM tracks
            WHERE id = ? AND user = ?
        """, (track_id, user)).fetchone()

        if row is None:
            return False

        file_path = row["file_path"]

        conn.execute("""
            DELETE FROM tracks
            WHERE id = ? AND user = ?
        """, (track_id, user))

    # Delete the physical file only after the database deletion.
    if file_path and os.path.isfile(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass

    return True
