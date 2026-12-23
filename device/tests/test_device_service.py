import grpc
import pytest

from app.config import Settings
from app.database import DeviceDatabase
from app.generated import device_pb2 as pb
from app.service import DeviceServicer

DEFAULTS = {"name": "ap", "mac_address": "02:00:00:00:00:01", "ssid": "s", "vlan_id": 1,
            "location": "lab", "device_type": "access_point"}


class Abort(Exception):
    pass


class Ctx:
    def abort(self, code, msg):
        self.code, self.msg = code, msg
        raise Abort(msg)


@pytest.fixture
def servicer(tmp_path):
    settings = Settings("dev-x", 50051, str(tmp_path / "d.db"), "1.0.0", "ap", "02:00:00:00:00:01",
                        "s", 1, "lab", "access_point", "WARNING")
    return DeviceServicer(DeviceDatabase(settings.db_path, "dev-x", DEFAULTS), settings), settings


def _req(**over):
    cfg = {**DEFAULTS, **over}
    return pb.ApplyConfigurationRequest(config=pb.DeviceConfig(**cfg))


def test_identity_and_initial_version(servicer):
    svc, _ = servicer
    info = svc.GetDeviceInfo(pb.GetDeviceInfoRequest(), Ctx())
    assert info.device_id == "dev-x" and info.config_version == 0


def test_apply_bumps_version_and_is_idempotent(servicer):
    svc, _ = servicer
    assert svc.ApplyConfiguration(_req(ssid="corp"), Ctx()).config_version == 1
    assert svc.ApplyConfiguration(_req(ssid="corp"), Ctx()).config_version == 1  # unchanged
    assert svc.GetConfiguration(pb.GetConfigurationRequest(), Ctx()).config.ssid == "corp"


def test_invalid_config_rejected(servicer):
    svc, _ = servicer
    ctx = Ctx()
    with pytest.raises(Abort):
        svc.ApplyConfiguration(_req(vlan_id=9999), ctx)
    assert ctx.code == grpc.StatusCode.INVALID_ARGUMENT


def test_config_persists_across_restart(tmp_path):
    path = str(tmp_path / "p.db")
    DeviceDatabase(path, "dev-x", DEFAULTS).apply_config({**DEFAULTS, "ssid": "kept"})
    reopened = DeviceDatabase(path, "dev-x", DEFAULTS)
    cfg = reopened.get_config()
    assert cfg["ssid"] == "kept" and cfg["version"] == 1
