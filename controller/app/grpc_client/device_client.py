"""gRPC client used by the controller to talk to devices.

Returns plain dicts so that upper layers do not depend on protobuf types.
"""
import grpc

from app.domain import CONFIG_FIELDS, utc_now
from app.generated import device_pb2 as pb
from app.generated import device_pb2_grpc as pb_grpc


class DeviceRpcError(Exception):
    def __init__(self, code: grpc.StatusCode, details: str):
        self.code = code
        self.details = details or ""
        super().__init__(f"{code.name}: {self.details}")

    @property
    def reason(self) -> str:
        return f"{self.code.name}: {self.details}".strip()

    @property
    def timed_out(self) -> bool:
        return self.code == grpc.StatusCode.DEADLINE_EXCEEDED


def _config_to_dict(cfg: pb.DeviceConfig) -> dict:
    return {field: getattr(cfg, field) for field in CONFIG_FIELDS}


class DeviceClient:
    def __init__(self, rpc_timeout: float, echo_timeout: float):
        self._rpc_timeout = rpc_timeout
        self._echo_timeout = echo_timeout

    async def _call(self, ip: str, port: int, method: str, request, timeout: float):
        # A short-lived channel per call keeps things simple and never goes stale
        # when a device container is stopped and restarted.
        async with grpc.aio.insecure_channel(f"{ip}:{port}") as channel:
            stub = pb_grpc.DeviceServiceStub(channel)
            try:
                return await getattr(stub, method)(request, timeout=timeout)
            except grpc.aio.AioRpcError as exc:
                raise DeviceRpcError(exc.code(), exc.details()) from exc

    async def get_device_info(self, ip: str, port: int) -> dict:
        resp = await self._call(ip, port, "GetDeviceInfo", pb.GetDeviceInfoRequest(), self._rpc_timeout)
        return {
            "device_id": resp.device_id,
            "firmware_version": resp.firmware_version,
            "config_version": resp.config_version,
            **_config_to_dict(resp.config),
        }

    async def apply_configuration(self, ip: str, port: int, config: dict) -> dict:
        request = pb.ApplyConfigurationRequest(config=pb.DeviceConfig(**{f: config[f] for f in CONFIG_FIELDS}))
        resp = await self._call(ip, port, "ApplyConfiguration", request, self._rpc_timeout)
        return {"success": resp.success, "config_version": resp.config_version,
                "message": resp.message, "updated_at": resp.updated_at}

    async def get_configuration(self, ip: str, port: int) -> dict:
        resp = await self._call(ip, port, "GetConfiguration", pb.GetConfigurationRequest(), self._rpc_timeout)
        return {"config": _config_to_dict(resp.config), "config_version": resp.config_version,
                "updated_at": resp.updated_at}

    async def echo(self, ip: str, port: int, message: str = "ping") -> dict:
        request = pb.EchoRequest(message=message, sent_at=utc_now())
        resp = await self._call(ip, port, "Echo", request, self._echo_timeout)
        return {"message": resp.message, "device_id": resp.device_id, "received_at": resp.received_at,
                "uptime_seconds": resp.uptime_seconds, "config_version": resp.config_version}
