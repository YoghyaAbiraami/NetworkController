"""Device-side SQLite: identity + applied configuration + version."""
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone

CONFIG_FIELDS = ("name", "mac_address", "ssid", "vlan_id", "location", "device_type")
_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS identity (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    device_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    mac_address TEXT NOT NULL,
    ssid TEXT NOT NULL,
    vlan_id INTEGER NOT NULL,
    location TEXT NOT NULL,
    device_type TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_config(cfg: dict) -> str | None:
    """Return an error message or None if the configuration is acceptable."""
    if not cfg["name"].strip():
        return "name must not be empty"
    if not _MAC_RE.match(cfg["mac_address"]):
        return "mac_address must look like aa:bb:cc:dd:ee:ff"
    if not 1 <= len(cfg["ssid"]) <= 32:
        return "ssid must be 1-32 characters"
    if not 1 <= cfg["vlan_id"] <= 4094:
        return "vlan_id must be between 1 and 4094"
    if not cfg["device_type"]:
        return "device_type must not be empty"
    return None


class DeviceDatabase:
    def __init__(self, path: str, device_id: str, defaults: dict):
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._path = path
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            conn.execute(
                "INSERT INTO identity (id, device_id) VALUES (1, ?) "
                "ON CONFLICT(id) DO UPDATE SET device_id = excluded.device_id",
                (device_id,),
            )
            if conn.execute("SELECT 1 FROM config WHERE id = 1").fetchone() is None:
                conn.execute(
                    "INSERT INTO config (id, name, mac_address, ssid, vlan_id, location, device_type, version, updated_at) "
                    "VALUES (1, ?, ?, ?, ?, ?, ?, 0, ?)",
                    (*[defaults[f] for f in CONFIG_FIELDS], now()),
                )

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self._path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_config(self) -> dict:
        with self._connect() as conn:
            return dict(conn.execute("SELECT * FROM config WHERE id = 1").fetchone())

    def apply_config(self, new: dict) -> tuple[dict, bool]:
        """Store config. Identical config does not bump the version (idempotent)."""
        with self._lock, self._connect() as conn:
            current = dict(conn.execute("SELECT * FROM config WHERE id = 1").fetchone())
            if all(current[f] == new[f] for f in CONFIG_FIELDS):
                return current, False
            conn.execute(
                "UPDATE config SET name=?, mac_address=?, ssid=?, vlan_id=?, location=?, device_type=?, "
                "version = version + 1, updated_at = ? WHERE id = 1",
                (*[new[f] for f in CONFIG_FIELDS], now()),
            )
            return dict(conn.execute("SELECT * FROM config WHERE id = 1").fetchone()), True
