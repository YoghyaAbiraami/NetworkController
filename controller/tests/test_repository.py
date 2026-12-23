import sqlite3

import pytest

from app.db import Database
from app.repositories.device_repository import DeviceRepository


def make(repo, device_id="d1", ip="10.0.0.1"):
    return repo.create(device_id=device_id, ip_address=ip, port=50051, name="n", mac_address="aa:bb:cc:dd:ee:ff",
                       ssid="s", vlan_id=1, location="", device_type="switch")


@pytest.fixture
def repo(tmp_path):
    return DeviceRepository(Database(str(tmp_path / "t.db")))


def test_crud(repo):
    device = make(repo)
    assert repo.get(device["id"])["device_id"] == "d1"
    assert repo.get_by_ip("10.0.0.1")["id"] == device["id"]
    updated = repo.update_fields(device["id"], ssid="new")
    assert updated["ssid"] == "new"
    assert len(repo.list()) == 1
    assert repo.delete(device["id"]) is True
    assert repo.get(device["id"]) is None


def test_uniqueness_enforced(repo):
    make(repo)
    with pytest.raises(sqlite3.IntegrityError):
        make(repo, device_id="d2")            # same IP
    with pytest.raises(sqlite3.IntegrityError):
        make(repo, ip="10.0.0.2")             # same device_id


def test_history_is_deleted_with_device(repo):
    device = make(repo)
    repo.add_history(device["id"], "online", "x")
    assert len(repo.list_history(device["id"])) == 1
    repo.delete(device["id"])
    assert repo.list_history(device["id"]) == []


def test_rejects_unknown_columns(repo):
    device = make(repo)
    with pytest.raises(ValueError):
        repo.update_fields(device["id"], hacked="1")
