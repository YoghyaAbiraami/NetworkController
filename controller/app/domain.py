"""Shared constants and small helpers."""
from datetime import datetime, timezone

# Fields that form the device configuration (pushed over gRPC).
CONFIG_FIELDS = ("name", "mac_address", "ssid", "vlan_id", "location", "device_type")
DEVICE_TYPES = ("access_point", "switch", "router", "gateway")


class Status:
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


class SyncStatus:
    SYNCED = "synced"
    OUT_OF_SYNC = "out_of_sync"
    DEVICE_UNREACHABLE = "device_unreachable"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
