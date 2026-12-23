from concurrent import futures

import grpc
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.domain import CONFIG_FIELDS
from app.generated import device_pb2 as pb
from app.generated import device_pb2_grpc as pb_grpc
from app.main import create_app


class FakeServicer(pb_grpc.DeviceServiceServicer):
    """In-memory stand-in for a device, speaking the real protocol."""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.config = {"name": "fake-ap", "mac_address": "02:00:00:00:00:01", "ssid": "initial",
                       "vlan_id": 1, "location": "lab", "device_type": "access_point"}
        self.version = 0
        self.echoes = 0

    def _cfg(self):
        return pb.DeviceConfig(**self.config)

    def GetDeviceInfo(self, request, context):
        return pb.DeviceInfo(device_id=self.device_id, firmware_version="test",
                             config_version=self.version, config=self._cfg())

    def ApplyConfiguration(self, request, context):
        new = {f: getattr(request.config, f) for f in CONFIG_FIELDS}
        if new != self.config:
            self.config, self.version = new, self.version + 1
        return pb.ApplyConfigurationResponse(success=True, config_version=self.version,
                                             message="ok", updated_at="now")

    def GetConfiguration(self, request, context):
        return pb.GetConfigurationResponse(config=self._cfg(), config_version=self.version, updated_at="now")

    def Echo(self, request, context):
        self.echoes += 1
        return pb.EchoResponse(message=request.message, device_id=self.device_id, received_at="now",
                               uptime_seconds=1, config_version=self.version)


class FakeDevice:
    def __init__(self, device_id: str = "ap-test"):
        self.servicer = FakeServicer(device_id)
        self.port = 0
        self.server = None

    def start(self):
        self.server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
        pb_grpc.add_DeviceServiceServicer_to_server(self.servicer, self.server)
        self.port = self.server.add_insecure_port(f"127.0.0.1:{self.port}")  # reuse port on restart
        self.server.start()
        return self

    def stop(self):
        self.server.stop(0).wait()


@pytest.fixture
def fake_device():
    device = FakeDevice().start()
    yield device
    device.stop()


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=str(tmp_path / "controller.db"), monitor_enabled=False,
                    echo_timeout_seconds=1.0, rpc_timeout_seconds=1.0, log_level="WARNING")


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client
