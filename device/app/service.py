"""gRPC servicer implementing DeviceService."""
import logging
import time

import grpc

from app.config import Settings
from app.database import CONFIG_FIELDS, DeviceDatabase, now, validate_config
from app.generated import device_pb2 as pb
from app.generated import device_pb2_grpc as pb_grpc

log = logging.getLogger(__name__)


def _to_pb(cfg: dict) -> pb.DeviceConfig:
    return pb.DeviceConfig(**{f: cfg[f] for f in CONFIG_FIELDS})


class DeviceServicer(pb_grpc.DeviceServiceServicer):
    def __init__(self, db: DeviceDatabase, settings: Settings):
        self._db = db
        self._settings = settings
        self._started = time.monotonic()

    def GetDeviceInfo(self, request, context):
        cfg = self._db.get_config()
        return pb.DeviceInfo(
            device_id=self._settings.device_id,
            firmware_version=self._settings.firmware_version,
            config_version=cfg["version"],
            config=_to_pb(cfg),
        )

    def ApplyConfiguration(self, request, context):
        new = {f: getattr(request.config, f) for f in CONFIG_FIELDS}
        error = validate_config(new)
        if error:
            log.warning("config rejected", extra={"device_id": self._settings.device_id, "error": error})
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, error)
        cfg, changed = self._db.apply_config(new)
        log.info("config applied", extra={"device_id": self._settings.device_id,
                                          "version": cfg["version"], "changed": changed})
        return pb.ApplyConfigurationResponse(
            success=True,
            config_version=cfg["version"],
            message="configuration applied" if changed else "configuration unchanged",
            updated_at=cfg["updated_at"],
        )

    def GetConfiguration(self, request, context):
        cfg = self._db.get_config()
        return pb.GetConfigurationResponse(config=_to_pb(cfg), config_version=cfg["version"],
                                           updated_at=cfg["updated_at"])

    def Echo(self, request, context):
        cfg = self._db.get_config()
        log.info("echo", extra={"device_id": self._settings.device_id, "echo_message": request.message})
        return pb.EchoResponse(
            message=request.message,
            device_id=self._settings.device_id,
            received_at=now(),
            uptime_seconds=int(time.monotonic() - self._started),
            config_version=cfg["version"],
        )
