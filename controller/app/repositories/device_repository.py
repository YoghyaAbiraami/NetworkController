"""Data access layer: the only place that talks SQL."""
from __future__ import annotations
from app.db import Database
from app.domain import utc_now

COLUMNS = {
    "device_id", "ip_address", "port", "name", "mac_address", "ssid", "vlan_id", "location",
    "device_type", "firmware_version", "status", "consecutive_failures", "last_seen",
    "last_checked", "sync_status", "applied_version", "last_sync_at", "last_sync_error",
    "created_at", "updated_at",
}


def _check(fields: dict) -> None:
    unknown = set(fields) - COLUMNS
    if unknown:
        raise ValueError(f"Unknown column(s): {sorted(unknown)}")


class DeviceRepository:
    def __init__(self, db: Database):
        self._db = db

    # -- devices ---------------------------------------------------------
    def create(self, **fields) -> dict:
        now = utc_now()
        fields.update(created_at=now, updated_at=now)
        _check(fields)
        cols = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db.connection() as conn:
            cur = conn.execute(f"INSERT INTO devices ({cols}) VALUES ({marks})", tuple(fields.values()))
            new_id = cur.lastrowid
        return self.get(new_id)

    def get(self, pk: int) -> dict | None:
        return self._one("SELECT * FROM devices WHERE id = ?", (pk,))

    def get_by_ip(self, ip: str) -> dict | None:
        return self._one("SELECT * FROM devices WHERE ip_address = ?", (ip,))

    def get_by_device_id(self, device_id: str) -> dict | None:
        return self._one("SELECT * FROM devices WHERE device_id = ?", (device_id,))

    def list(self) -> list[dict]:
        with self._db.connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM devices ORDER BY id")]

    def update_fields(self, pk: int, **fields) -> dict | None:
        fields["updated_at"] = utc_now()
        _check(fields)
        assignments = ", ".join(f"{k} = ?" for k in fields)
        with self._db.connection() as conn:
            conn.execute(f"UPDATE devices SET {assignments} WHERE id = ?", (*fields.values(), pk))
        return self.get(pk)

    def delete(self, pk: int) -> bool:
        with self._db.connection() as conn:
            return conn.execute("DELETE FROM devices WHERE id = ?", (pk,)).rowcount > 0

    # -- history ---------------------------------------------------------
    def add_history(self, device_pk: int, status: str, reason: str = "") -> None:
        with self._db.connection() as conn:
            conn.execute(
                "INSERT INTO status_history (device_pk, status, reason, timestamp) VALUES (?, ?, ?, ?)",
                (device_pk, status, reason, utc_now()),
            )

    def list_history(self, device_pk: int, limit: int = 200) -> list[dict]:
        with self._db.connection() as conn:
            rows = conn.execute(
                "SELECT id, status, reason, timestamp FROM status_history "
                "WHERE device_pk = ? ORDER BY id DESC LIMIT ?",
                (device_pk, limit),
            )
            return [dict(r) for r in rows]

    # -- summary ---------------------------------------------------------
    def counts(self) -> dict:
        with self._db.connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
            by_status = {r[0]: r[1] for r in conn.execute("SELECT status, COUNT(*) FROM devices GROUP BY status")}
            by_sync = {r[0]: r[1] for r in conn.execute("SELECT sync_status, COUNT(*) FROM devices GROUP BY sync_status")}
        return {"total": total, "by_status": by_status, "by_sync": by_sync}

    def _one(self, sql: str, params: tuple) -> dict | None:
        with self._db.connection() as conn:
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row else None
