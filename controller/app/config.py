"""Runtime configuration. Everything comes from environment variables."""
import os
from dataclasses import dataclass


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    db_path: str = "/data/controller.db"
    device_grpc_port: int = 50051
    monitor_enabled: bool = True
    monitor_interval_seconds: float = 60.0
    echo_timeout_seconds: float = 5.0
    rpc_timeout_seconds: float = 5.0
    failure_threshold: int = 2
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            db_path=os.getenv("DB_PATH", cls.db_path),
            device_grpc_port=int(os.getenv("DEVICE_GRPC_PORT", cls.device_grpc_port)),
            monitor_enabled=_bool("MONITOR_ENABLED", True),
            monitor_interval_seconds=float(os.getenv("MONITOR_INTERVAL_SECONDS", cls.monitor_interval_seconds)),
            echo_timeout_seconds=float(os.getenv("ECHO_TIMEOUT_SECONDS", cls.echo_timeout_seconds)),
            rpc_timeout_seconds=float(os.getenv("RPC_TIMEOUT_SECONDS", cls.rpc_timeout_seconds)),
            failure_threshold=int(os.getenv("FAILURE_THRESHOLD", cls.failure_threshold)),
            log_level=os.getenv("LOG_LEVEL", cls.log_level),
        )
