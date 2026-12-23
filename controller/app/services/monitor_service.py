"""Background health monitoring using gRPC Echo."""
import asyncio
import logging

from app.config import Settings
from app.domain import Status, SyncStatus, utc_now
from app.grpc_client.device_client import DeviceClient, DeviceRpcError
from app.repositories.device_repository import DeviceRepository
from app.services.device_service import DeviceService

log = logging.getLogger(__name__)


class IdentityMismatch(Exception):
    pass


class MonitorService:
    def __init__(self, repo: DeviceRepository, client: DeviceClient, service: DeviceService, settings: Settings):
        self._repo = repo
        self._client = client
        self._service = service
        self._settings = settings

    async def run_forever(self) -> None:
        log.info("monitor started", extra={"interval": self._settings.monitor_interval_seconds})
        while True:
            try:
                await self.run_cycle()
            except asyncio.CancelledError:
                raise
            except Exception:  # never let the loop die
                log.exception("monitor cycle crashed")
            await asyncio.sleep(self._settings.monitor_interval_seconds)

    async def run_cycle(self) -> None:
        devices = self._repo.list()
        results = await asyncio.gather(*(self.check_device(d) for d in devices), return_exceptions=True)
        for device, result in zip(devices, results):
            if isinstance(result, Exception):
                log.error("device check crashed", extra={"device_id": device["device_id"], "error": repr(result)})

    async def check_device(self, device: dict) -> None:
        try:
            resp = await self._client.echo(device["ip_address"], device["port"], "ping")
            if resp["device_id"] != device["device_id"]:
                raise IdentityMismatch(
                    f"identity mismatch: expected {device['device_id']}, device reported {resp['device_id']}"
                )
        except DeviceRpcError as exc:
            self._on_failure(device["id"], exc.reason)
        except IdentityMismatch as exc:
            self._on_failure(device["id"], str(exc))
        else:
            await self._on_success(device["id"], resp)

    def _on_failure(self, pk: int, reason: str) -> None:
        device = self._repo.get(pk)
        if device is None:  # removed while the echo was in flight
            return
        failures = device["consecutive_failures"] + 1
        updates = {"consecutive_failures": failures, "last_checked": utc_now()}
        went_offline = failures >= self._settings.failure_threshold and device["status"] != Status.OFFLINE
        if went_offline:
            updates.update(status=Status.OFFLINE, sync_status=SyncStatus.DEVICE_UNREACHABLE)
        self._repo.update_fields(pk, **updates)
        log.warning("echo failed", extra={"device_id": device["device_id"], "failures": failures, "error": reason})
        if went_offline:
            self._repo.add_history(pk, Status.OFFLINE, f"{failures} consecutive echo failures: {reason}")
            log.warning("device offline", extra={"device_id": device["device_id"]})

    async def _on_success(self, pk: int, resp: dict) -> None:
        device = self._repo.get(pk)
        if device is None:
            return
        now = utc_now()
        updates = {"consecutive_failures": 0, "last_seen": now, "last_checked": now}
        came_online = device["status"] != Status.ONLINE
        if came_online:
            updates["status"] = Status.ONLINE
        self._repo.update_fields(pk, **updates)
        if came_online:
            self._repo.add_history(pk, Status.ONLINE, "echo succeeded")
            log.info("device online", extra={"device_id": device["device_id"]})
        # Self-healing: push desired config if the device is behind or never confirmed it.
        needs_sync = (
            device["sync_status"] != SyncStatus.SYNCED
            or resp["config_version"] != device["applied_version"]
        )
        if needs_sync:
            log.info("re-syncing configuration", extra={"device_id": device["device_id"]})
            await self._service.push_desired(pk)
