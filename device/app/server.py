"""Entry point: python -m app.server"""
import logging
import signal
from concurrent import futures

import grpc

from app.config import Settings
from app.database import CONFIG_FIELDS, DeviceDatabase
from app.generated import device_pb2_grpc as pb_grpc
from app.logging_setup import configure_logging
from app.service import DeviceServicer

log = logging.getLogger(__name__)


def main() -> None:
    settings = Settings.from_env()
    configure_logging(settings.log_level)
    defaults = {
        "name": settings.default_name,
        "mac_address": settings.default_mac,
        "ssid": settings.default_ssid,
        "vlan_id": settings.default_vlan,
        "location": settings.default_location,
        "device_type": settings.default_type,
    }
    assert set(defaults) == set(CONFIG_FIELDS)
    db = DeviceDatabase(settings.db_path, settings.device_id, defaults)

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    pb_grpc.add_DeviceServiceServicer_to_server(DeviceServicer(db, settings), server)
    server.add_insecure_port(f"0.0.0.0:{settings.grpc_port}")
    server.start()
    log.info("device gRPC server started", extra={"device_id": settings.device_id, "port": settings.grpc_port})

    signal.signal(signal.SIGTERM, lambda *_: server.stop(2))
    signal.signal(signal.SIGINT, lambda *_: server.stop(2))
    server.wait_for_termination()


if __name__ == "__main__":
    main()
