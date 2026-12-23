"""SQLite connection handling and schema for the controller."""
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id            TEXT NOT NULL UNIQUE,
    ip_address           TEXT NOT NULL UNIQUE,
    port                 INTEGER NOT NULL,
    name                 TEXT NOT NULL,
    mac_address          TEXT NOT NULL,
    ssid                 TEXT NOT NULL,
    vlan_id              INTEGER NOT NULL,
    location             TEXT NOT NULL DEFAULT '',
    device_type          TEXT NOT NULL,
    firmware_version     TEXT NOT NULL DEFAULT '',
    status               TEXT NOT NULL DEFAULT 'unknown',
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    last_seen            TEXT,
    last_checked         TEXT,
    sync_status          TEXT NOT NULL DEFAULT 'out_of_sync',
    applied_version      INTEGER NOT NULL DEFAULT 0,
    last_sync_at         TEXT,
    last_sync_error      TEXT,
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS status_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    device_pk  INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    status     TEXT NOT NULL,
    reason     TEXT NOT NULL DEFAULT '',
    timestamp  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_device ON status_history(device_pk, id DESC);
"""


class Database:
    def __init__(self, path: str):
        self.path = path
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
