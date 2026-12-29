"""Visuals database (dbv = database visuals).

Stores generated visuals separately for each user.
Database: VOXY/visuals.db
User visual folders: VOXY/users/<user_id>/visuals/
"""

import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime

APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
USERS_DIR = os.path.join(APP_DIR, "users")
VISUALS_DB = os.path.join(APP_DIR, "visuals.db")


def _connect():
    os.makedirs(APP_DIR, exist_ok=True)

    conn = sqlite3.connect(VISUALS_DB)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize_user(user):
    """Normalize the logged-in user's email."""

    if not user or not isinstance(user, str):
        return None

    user = user.strip().lower()

    return user if user else None


def get_user_visuals_dir(user):
    """Get the visual storage folder belonging to one user."""

    user = _normalize_user(user)

    if user is None:
        raise ValueError("A valid logged-in user is required.")

    safe_user = re.sub(r"[^a-zA-Z0-9_.-]", "_", user)

    user_visuals_dir = os.path.join(
        USERS_DIR,
        safe_user,
        "visuals"
    )

    os.makedirs(user_visuals_dir, exist_ok=True)

    return user_visuals_dir


def init():
    """Create the visuals table and migrate older databases."""

    os.makedirs(APP_DIR, exist_ok=True)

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
                created_at TEXT NOT NULL,
                video_path TEXT,
                analysis TEXT,
                user TEXT
            )
        """)

        # Migrate older databases.
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(visuals)"
            ).fetchall()
        }

        for column, column_type in (
            ("video_path", "TEXT"),
            ("analysis", "TEXT"),
            ("user", "TEXT")
        ):
            if column not in columns:
                conn.execute(
                    f"ALTER TABLE visuals ADD COLUMN {column} {column_type}"
                )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_visuals_user
            ON visuals(user)
        """)


def add_visual(
    track_id,
    track_title,
    theme,
    mood,
    style,
    notes,
    image_path=None,
    video_path=None,
    analysis=None,
    user=None
):
    """Save a generated visual for the logged-in user."""

    user = _normalize_user(user)

    if user is None:
        raise ValueError("A valid logged-in user is required.")

    with closing(_connect()) as conn, conn:

        cur = conn.execute("""
            INSERT INTO visuals (
                track_id,
                track_title,
                theme,
                mood,
                style,
                notes,
                image_path,
                created_at,
                video_path,
                analysis,
                user
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            track_id,
            track_title,
            theme,
            mood,
            style,
            notes,
            image_path or "",
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            video_path,
            json.dumps(analysis or {}, default=str),
            user
        ))

        return cur.lastrowid


def list_visuals(user):
    """Return only visuals belonging to the requested user."""

    user = _normalize_user(user)

    if user is None:
        return []

    with closing(_connect()) as conn:

        return conn.execute("""
            SELECT *
            FROM visuals
            WHERE user = ?
            ORDER BY id DESC
        """, (user,)).fetchall()


def delete_visual(visual_id, user):
    """Delete a visual only if it belongs to the requested user."""

    user = _normalize_user(user)

    if user is None:
        return False

    with closing(_connect()) as conn, conn:

        row = conn.execute("""
            SELECT image_path, video_path
            FROM visuals
            WHERE id = ? AND user = ?
        """, (visual_id, user)).fetchone()

        if row is None:
            return False

        conn.execute("""
            DELETE FROM visuals
            WHERE id = ? AND user = ?
        """, (visual_id, user))

    # Delete associated files after database deletion.
    for path in (row["image_path"], row["video_path"]):
        if path and os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass

    return True
