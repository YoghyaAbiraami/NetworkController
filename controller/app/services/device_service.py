"""Business logic: onboarding, configuration push/sync, queries."""
import asyncio
import logging
import sqlite3

from app.config import Settings
from app.domain import CONFIG_FIELDS, Status, SyncStatus, utc_now
from app.errors import Conflict, DeviceUnreachable, NotFound
from app.grpc_client.device_client import DeviceClient, DeviceRpcError
from app.repositories.device_repository import DeviceRepository

log = logging.getLogger(__name__)


class DeviceService:
    def __init__(self, repo: DeviceRepository, client: DeviceClient, settings: Settings):
        self._repo = repo
        self._client = client
        self._settings = settings
        self._locks: dict[int, asyncio.Lock] = {}

    def _lock(self, pk: int) -> asyncio.Lock:
        return self._locks.setdefault(pk, asyncio.Lock())

    # -- queries ---------------------------------------------------------
    def list_devices(self) -> list[dict]:
        return self._repo.list()

    def get_device(self, pk: int) -> dict:
        device = self._repo.get(pk)
        if device is None:
            raise NotFound(f"Device {pk} not found")
        return device

    def history(self, pk: int) -> list[dict]:
        self.get_device(pk)
        return self._repo.list_history(pk)

    def summary(self) -> dict:
        counts = self._repo.counts()
        by_status, by_sync = counts["by_status"], counts["by_sync"]
        return {
            "total": counts["total"],
            "online": by_status.get(Status.ONLINE, 0),
            "offline": by_status.get(Status.OFFLINE, 0),
            "unknown": by_status.get(Status.UNKNOWN, 0),
            "synced": by_sync.get(SyncStatus.SYNCED, 0),
            "out_of_sync": by_sync.get(SyncStatus.OUT_OF_SYNC, 0),
            "device_unreachable": by_sync.get(SyncStatus.DEVICE_UNREACHABLE, 0),
            "monitor_interval_seconds": self._settings.monitor_interval_seconds,
        }

    # -- onboarding ------------------------------------------------------
    async def onboard(self, ip_address: str, port: int | None = None) -> dict:
        port = port or self._settings.device_grpc_port
        if self._repo.get_by_ip(ip_address):
            raise Conflict(f"A device with IP {ip_address} is already registered")
        try:
            info = await self._client.get_device_info(ip_address, port)
        except DeviceRpcError as exc:
            log.warning("onboarding failed", extra={"ip": ip_address, "port": port, "error": exc.reason})
            raise DeviceUnreachable(
                f"Could not reach a device at {ip_address}:{port} ({exc.reason})",
                status_code=504 if exc.timed_out else 502,
            ) from exc
        if not info["device_id"]:
            raise DeviceUnreachable(f"Device at {ip_address}:{port} did not report a DEVICE_ID")
        if self._repo.get_by_device_id(info["device_id"]):
            raise Conflict(f"Device {info['device_id']} is already registered")
        now = utc_now()
        try:
            device = self._repo.create(
                device_id=info["device_id"],
                ip_address=ip_address,
                port=port,
                firmware_version=info["firmware_version"],
                status=Status.ONLINE,
                last_seen=now,
                last_checked=now,
                sync_status=SyncStatus.SYNCED,
                applied_version=info["config_version"],
                last_sync_at=now,
                **{f: info[f] for f in CONFIG_FIELDS},
            )
        except sqlite3.IntegrityError as exc:
            raise Conflict("Device is already registered") from exc
        self._repo.add_history(device["id"], Status.ONLINE, "onboarded")
        log.info("device onboarded", extra={"device_id": device["device_id"], "ip": ip_address})
        return device

    # -- configuration ---------------------------------------------------
    async def update_config(self, pk: int, changes: dict) -> dict:
        """Store desired config, then push it. Desired config is kept even if the push fails."""
        self.get_device(pk)
        self._repo.update_fields(pk, sync_status=SyncStatus.OUT_OF_SYNC, **changes)
        return await self.push_desired(pk)

    async def push_desired(self, pk: int) -> dict:
        async with self._lock(pk):
            device = self.get_device(pk)
            desired = {f: device[f] for f in CONFIG_FIELDS}
            try:
                resp = await self._client.apply_configuration(device["ip_address"], device["port"], desired)
            except DeviceRpcError as exc:
                self._repo.update_fields(pk, sync_status=SyncStatus.OUT_OF_SYNC, last_sync_error=exc.reason)
                log.warning("config push failed", extra={"device_id": device["device_id"], "error": exc.reason})
            else:
                self._repo.update_fields(
                    pk,
                    sync_status=SyncStatus.SYNCED,
                    applied_version=resp["config_version"],
                    last_sync_at=utc_now(),
                    last_sync_error=None,
                )
                log.info("config pushed", extra={"device_id": device["device_id"], "version": resp["config_version"]})
            return self.get_device(pk)

    async def get_config(self, pk: int) -> dict:
        device = self.get_device(pk)
        result = {
            "desired": {f: device[f] for f in CONFIG_FIELDS},
            "sync_status": device["sync_status"],
            "applied_version": device["applied_version"],
            "last_sync_at": device["last_sync_at"],
            "last_sync_error": device["last_sync_error"],
            "live": None,
            "live_error": None,
        }
        if device["status"] == Status.OFFLINE:
            result["live_error"] = "device is offline"
            return result
        try:
            result["live"] = await self._client.get_configuration(device["ip_address"], device["port"])
        except DeviceRpcError as exc:
            result["live_error"] = exc.reason
        return result

    def delete(self, pk: int) -> None:
        device = self.get_device(pk)
        self._repo.delete(pk)
        self._locks.pop(pk, None)
        log.info("device removed", extra={"device_id": device["device_id"]})
