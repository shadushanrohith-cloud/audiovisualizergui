
"""VOXY Tracks Database."""

import os
import sqlite3

from contextlib import closing
from datetime import datetime


APP_DIR = os.path.join(os.path.expanduser("~"), "VOXY")
TRACKS_DIR = os.path.join(APP_DIR, "tracks")
TRACKS_DB = os.path.join(APP_DIR, "tracks.db")


def _connect():
    os.makedirs(APP_DIR, exist_ok=True)

    conn = sqlite3.connect(TRACKS_DB)
    conn.row_factory = sqlite3.Row

    return conn


def init():
    """Initialize the database and safely upgrade older databases."""

    os.makedirs(TRACKS_DIR, exist_ok=True)

    with closing(_connect()) as conn, conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                size_bytes INTEGER,
                added_at TEXT NOT NULL,
                owner_username TEXT NOT NULL DEFAULT ''
            )
        """)

        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(tracks)"
            ).fetchall()
        ]

        if "owner_username" not in columns:
            conn.execute("""
                ALTER TABLE tracks
                ADD COLUMN owner_username TEXT NOT NULL DEFAULT ''
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tracks_owner
            ON tracks(owner_username)
        """)


def claim_legacy_tracks(username):
    """
    Assign existing ownerless tracks to the first account
    that claims them.
    """

    if not username:
        return

    with closing(_connect()) as conn, conn:

        conn.execute(
            """
            UPDATE tracks
            SET owner_username = ?
            WHERE owner_username = ''
            """,
            (username.strip().lower(),)
        )


def add_track(title, file_path, size_bytes, owner_username=""):
    """Add a track belonging to a specific account."""

    if not owner_username:
        raise ValueError("A logged-in username is required.")

    with closing(_connect()) as conn, conn:

        cur = conn.execute(
            """
            INSERT INTO tracks (
                title,
                file_path,
                size_bytes,
                added_at,
                owner_username
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                title,
                file_path,
                size_bytes,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                owner_username.strip().lower()
            )
        )

        return cur.lastrowid


def list_tracks(owner_username=None):
    """Return tracks belonging to a particular user."""

    with closing(_connect()) as conn:

        if not owner_username:
            return conn.execute(
                """
                SELECT * FROM tracks
                ORDER BY id DESC
                """
            ).fetchall()

        return conn.execute(
            """
            SELECT * FROM tracks
            WHERE owner_username = ?
            ORDER BY id DESC
            """,
            (owner_username.strip().lower(),)
        ).fetchall()


def count_tracks(owner_username):
    """Return the number of tracks currently stored by a user."""

    if not owner_username:
        return 0

    with closing(_connect()) as conn:

        result = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM tracks
            WHERE owner_username = ?
            """,
            (owner_username.strip().lower(),)
        ).fetchone()

        return result["total"]


def delete_track(track_id, owner_username):
    """
    Delete a track only if it belongs to the logged-in user.

    Returns True when a database record was deleted.
    """

    if not owner_username:
        return False

    with closing(_connect()) as conn, conn:

        row = conn.execute(
            """
            SELECT file_path
            FROM tracks
            WHERE id = ? AND owner_username = ?
            """,
            (
                track_id,
                owner_username.strip().lower()
            )
        ).fetchone()

        if not row:
            return False

        conn.execute(
            """
            DELETE FROM tracks
            WHERE id = ? AND owner_username = ?
            """,
            (
                track_id,
                owner_username.strip().lower()
            )
        )

    file_path = row["file_path"]

    if os.path.exists(file_path):
        try:
            os.remove(file_path)

        except OSError as error:
            print(
                f"[Tracks] Could not remove audio file: {error}"
            )

    return True
