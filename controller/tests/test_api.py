"""API tests against a real in-process gRPC device (see conftest.FakeDevice)."""


def onboard(client, device):
    return client.post("/api/devices", json={"ip_address": "127.0.0.1", "port": device.port})


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_onboarding_success(client, fake_device):
    resp = onboard(client, fake_device)
    assert resp.status_code == 201
    body = resp.json()
    assert body["device_id"] == "ap-test"
    assert body["status"] == "online" and body["sync_status"] == "synced"
    assert client.get("/api/devices").json()[0]["id"] == body["id"]
    assert client.get(f"/api/devices/{body['id']}").status_code == 200
    assert client.get("/api/summary").json()["online"] == 1


def test_duplicate_ip_is_409(client, fake_device):
    assert onboard(client, fake_device).status_code == 201
    resp = onboard(client, fake_device)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "conflict"


def test_duplicate_device_id_is_409(client, fake_device):
    client.app.state.components.repo.create(
        device_id="ap-test", ip_address="10.9.9.9", port=50051, name="x", mac_address="aa:bb:cc:dd:ee:ff",
        ssid="s", vlan_id=1, location="", device_type="switch")
    assert onboard(client, fake_device).status_code == 409


def test_unreachable_ip_fails_cleanly(client):
    resp = client.post("/api/devices", json={"ip_address": "127.0.0.1", "port": 1})
    assert resp.status_code in (502, 504)
    assert resp.json()["error"]["code"] == "device_unreachable"
    assert client.get("/api/devices").json() == []


def test_validation_errors_are_json(client, fake_device):
    assert client.post("/api/devices", json={"ip_address": "nope"}).status_code == 422
    device = onboard(client, fake_device).json()
    url = f"/api/devices/{device['id']}"
    for payload in ({"vlan_id": 5000}, {"mac_address": "zz"}, {"ip_address": "1.2.3.4"}, {}):
        resp = client.put(url, json=payload)
        assert resp.status_code == 422, payload
        assert resp.json()["error"]["code"] == "validation_error"


def test_unknown_device_is_404(client):
    resp = client.get("/api/devices/999")
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "not_found"


def test_config_update_is_pushed(client, fake_device):
    device = onboard(client, fake_device).json()
    resp = client.put(f"/api/devices/{device['id']}/config", json={"ssid": "corp", "vlan_id": 20})
    assert resp.status_code == 200
    body = resp.json()
    assert body["sync_status"] == "synced" and body["applied_version"] == 1
    assert fake_device.servicer.config["ssid"] == "corp"
    config = client.get(f"/api/devices/{device['id']}/config").json()
    assert config["desired"]["vlan_id"] == 20
    assert config["live"]["config"]["ssid"] == "corp"


def test_failed_push_keeps_desired_config_and_marks_out_of_sync(client, fake_device):
    device = onboard(client, fake_device).json()
    fake_device.stop()
    resp = client.put(f"/api/devices/{device['id']}", json={"ssid": "pending"})
    assert resp.status_code == 202
    assert resp.json()["sync_status"] == "out_of_sync"
    assert client.get(f"/api/devices/{device['id']}").json()["ssid"] == "pending"


def test_delete_and_history(client, fake_device):
    device = onboard(client, fake_device).json()
    history = client.get(f"/api/devices/{device['id']}/history").json()
    assert history[0]["status"] == "online"
    assert client.delete(f"/api/devices/{device['id']}").status_code == 204
    assert client.get(f"/api/devices/{device['id']}").status_code == 404
