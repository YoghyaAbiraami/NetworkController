"""Wires the layers together (repository -> client -> services)."""
from dataclasses import dataclass

from app.config import Settings
from app.db import Database
from app.grpc_client.device_client import DeviceClient
from app.repositories.device_repository import DeviceRepository
from app.services.device_service import DeviceService
from app.services.monitor_service import MonitorService


@dataclass
class Components:
    db: Database
    repo: DeviceRepository
    client: DeviceClient
    service: DeviceService
    monitor: MonitorService


def build_components(settings: Settings) -> Components:
    db = Database(settings.db_path)
    repo = DeviceRepository(db)
    client = DeviceClient(settings.rpc_timeout_seconds, settings.echo_timeout_seconds)
    service = DeviceService(repo, client, settings)
    monitor = MonitorService(repo, client, service, settings)
    return Components(db, repo, client, service, monitor)
