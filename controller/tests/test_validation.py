import pytest
from pydantic import ValidationError

from app.schemas import DeviceUpdate, OnboardRequest


def test_mac_is_normalised():
    assert DeviceUpdate(mac_address="AA-BB-CC-DD-EE-FF").mac_address == "aa:bb:cc:dd:ee:ff"


@pytest.mark.parametrize("payload", [
    {"mac_address": "not-a-mac"},
    {"vlan_id": 0},
    {"vlan_id": 4095},
    {"ssid": ""},
    {"ssid": "x" * 33},
    {"device_type": "toaster"},
    {"ip_address": "10.0.0.9", "ssid": "ok"},   # management IP is immutable
    {},                                          # nothing to update
    {"unknown_field": 1},
])
def test_invalid_updates_rejected(payload):
    with pytest.raises(ValidationError):
        DeviceUpdate(**payload)


def test_valid_update_changes():
    update = DeviceUpdate(ssid="corp", vlan_id=20, location="")
    assert update.changes() == {"ssid": "corp", "vlan_id": 20, "location": ""}


def test_onboard_ip_validation():
    assert OnboardRequest(ip_address=" 172.28.0.21 ").ip_address == "172.28.0.21"
    with pytest.raises(ValidationError):
        OnboardRequest(ip_address="not-an-ip")
    with pytest.raises(ValidationError):
        OnboardRequest(ip_address="10.0.0.1", port=70000)
