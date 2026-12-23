"""Device settings, all from environment variables (DEVICE_ID is mandatory)."""
import hashlib
import os
from dataclasses import dataclass


def _default_mac(device_id: str) -> str:
    digest = hashlib.md5(device_id.encode()).hexdigest()
    return "02:00:" + ":".join(digest[i:i + 2] for i in range(0, 8, 2))


@dataclass(frozen=True)
class Settings:
    device_id: str
    grpc_port: int
    db_path: str
    firmware_version: str
    default_name: str
    default_mac: str
    default_ssid: str
    default_vlan: int
    default_location: str
    default_type: str
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        device_id = os.getenv("DEVICE_ID", "").strip()
        if not device_id:
            raise RuntimeError("DEVICE_ID environment variable is required")
        return cls(
            device_id=device_id,
            grpc_port=int(os.getenv("GRPC_PORT", "50051")),
            db_path=os.getenv("DB_PATH", "/data/device.db"),
            firmware_version=os.getenv("FIRMWARE_VERSION", "1.0.0"),
            default_name=os.getenv("DEVICE_NAME", device_id),
            default_mac=os.getenv("MAC_ADDRESS", _default_mac(device_id)),
            default_ssid=os.getenv("SSID", "default-ssid"),
            default_vlan=int(os.getenv("VLAN_ID", "1")),
            default_location=os.getenv("LOCATION", "unassigned"),
            default_type=os.getenv("DEVICE_TYPE", "access_point"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
