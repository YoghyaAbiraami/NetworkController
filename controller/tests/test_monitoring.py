"""Integration test: controller <-> gRPC device through a full outage and recovery."""
import asyncio

from app.container import build_components


def test_offline_after_two_failures_then_auto_resync(settings, fake_device):
    async def scenario():
        c = build_components(settings)
        pk = (await c.service.onboard("127.0.0.1", fake_device.port))["id"]

        await c.monitor.run_cycle()                       # healthy echo
        assert c.repo.get(pk)["status"] == "online"
        assert fake_device.servicer.echoes == 1

        fake_device.stop()
        await c.monitor.run_cycle()                       # failure 1 -> still online
        device = c.repo.get(pk)
        assert device["status"] == "online" and device["consecutive_failures"] == 1
        await c.monitor.run_cycle()                       # failure 2 -> offline
        device = c.repo.get(pk)
        assert device["status"] == "offline"
        assert device["sync_status"] == "device_unreachable"

        update = await c.service.update_config(pk, {"ssid": "after-outage"})
        assert update["sync_status"] == "out_of_sync"     # desired kept, push failed

        fake_device.start()                               # device comes back
        await c.monitor.run_cycle()
        device = c.repo.get(pk)
        assert device["status"] == "online" and device["sync_status"] == "synced"
        assert fake_device.servicer.config["ssid"] == "after-outage"

        assert [h["status"] for h in c.repo.list_history(pk)] == ["online", "offline", "online"]

    asyncio.run(scenario())
