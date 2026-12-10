
"""
VOXY Track Database

Stores:
    ~/VOXY/tracks.db
    ~/VOXY/tracks/

Each track belongs to a specific username.
"""

import os
import sqlite3
from datetime import datetime


# --------------------------------------------------
# DATABASE PATHS
# --------------------------------------------------

APP_DIR = os.path.join(
    os.path.expanduser("~"),
    "VOXY"
)

TRACKS_DIR = os.path.join(
    APP_DIR,
    "tracks"
)

TRACKS_DB = os.path.join(
    APP_DIR,
    "tracks.db"
)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    os.makedirs(APP_DIR, exist_ok=True)
    os.makedirs(TRACKS_DIR, exist_ok=True)

    connection = sqlite3.connect(TRACKS_DB)
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init():
    """
    Create the database and upgrade an existing database
    when the owner_username column is missing.
    """

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                size_bytes INTEGER DEFAULT 0,
                added_at TEXT NOT NULL
            )
        """)

        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(tracks)"
            ).fetchall()
        ]

        if "owner_username" not in columns:

            connection.execute("""
                ALTER TABLE tracks
                ADD COLUMN owner_username TEXT
            """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_tracks_owner
            ON tracks(owner_username)
        """)

        connection.commit()


# --------------------------------------------------
# LEGACY TRACK MIGRATION
# --------------------------------------------------

def claim_legacy_tracks(username):
    """
    Assign existing tracks without an owner to the first
    logged-in user.

    This prevents old tracks from disappearing after
    introducing separate user libraries.
    """

    if not username:
        return

    username = username.strip().lower()

    with get_connection() as connection:

        connection.execute("""
            UPDATE tracks
            SET owner_username = ?
            WHERE owner_username IS NULL
               OR owner_username = ''
        """, (username,))

        connection.commit()


# --------------------------------------------------
# ADD TRACK
# --------------------------------------------------

def add_track(title, file_path, username=None):
    """
    Save a track belonging to a specific user.

    Returns:
        Track ID if successful.
        None if unsuccessful.
    """

    if not os.path.isfile(file_path):
        return None

    if not username:
        return None

    username = username.strip().lower()

    size_bytes = os.path.getsize(file_path)

    added_at = datetime.now().isoformat(
        timespec="seconds"
    )

    try:

        with get_connection() as connection:

            cursor = connection.execute("""
                INSERT INTO tracks (
                    title,
                    file_path,
                    size_bytes,
                    added_at,
                    owner_username
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                title,
                file_path,
                size_bytes,
                added_at,
                username
            ))

            connection.commit()

            return cursor.lastrowid

    except sqlite3.Error as error:

        print(
            f"[Database] Could not add track: {error}"
        )

        return None


# --------------------------------------------------
# LIST TRACKS
# --------------------------------------------------

def list_tracks(username=None):
    """
    Return only tracks belonging to the requested user.
    """

    if not username:
        return []

    username = username.strip().lower()

    try:

        with get_connection() as connection:

            rows = connection.execute("""
                SELECT *
                FROM tracks
                WHERE owner_username = ?
                ORDER BY added_at DESC
            """, (username,)).fetchall()

            return [
                dict(row)
                for row in rows
            ]

    except sqlite3.Error as error:

        print(
            f"[Database] Could not load tracks: {error}"
        )

        return []


# --------------------------------------------------
# COUNT STORED TRACKS
# --------------------------------------------------

def count_tracks(username=None):
    """
    Return the number of tracks currently stored
    for the requested user.
    """

    if not username:
        return 0

    username = username.strip().lower()

    try:

        with get_connection() as connection:

            result = connection.execute("""
                SELECT COUNT(*) AS total
                FROM tracks
                WHERE owner_username = ?
            """, (username,)).fetchone()

            return result["total"]

    except sqlite3.Error as error:

        print(
            f"[Database] Could not count tracks: {error}"
        )

        return 0


# --------------------------------------------------
# DELETE TRACK
# --------------------------------------------------

def delete_track(track_id, username=None):
    """
    Delete a track from the database and remove its audio file.

    IMPORTANT:
    This function does NOT change the account's lifetime
    upload count. Deleting a track only frees storage space.
    """

    if not username:
        return False

    username = username.strip().lower()

    try:

        with get_connection() as connection:

            row = connection.execute("""
                SELECT file_path
                FROM tracks
                WHERE id = ?
                  AND owner_username = ?
            """, (
                track_id,
                username
            )).fetchone()

            if not row:
                return False

            file_path = row["file_path"]

            connection.execute("""
                DELETE FROM tracks
                WHERE id = ?
                  AND owner_username = ?
            """, (
                track_id,
                username
            ))

            connection.commit()

        # Remove the actual audio file.
        if file_path and os.path.isfile(file_path):

            try:
                os.remove(file_path)

            except OSError as error:

                print(
                    f"[Database] Could not remove audio file: {error}"
                )

        return True

    except sqlite3.Error as error:

        print(
            f"[Database] Could not delete track: {error}"
        )

        return False


# --------------------------------------------------
# GET TRACK DETAILS
# --------------------------------------------------

def get_track(track_id, username=None):
    """
    Get one track belonging to the requested user.
    """

    if not username:
        return None

    username = username.strip().lower()

    try:

        with get_connection() as connection:

            row = connection.execute("""
                SELECT *
                FROM tracks
                WHERE id = ?
                  AND owner_username = ?
            """, (
                track_id,
                username
            )).fetchone()

            return dict(row) if row else None

    except sqlite3.Error as error:

        print(
            f"[Database] Could not get track: {error}"
        )

        return None


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

init()
