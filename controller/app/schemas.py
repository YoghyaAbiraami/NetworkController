"""Request validation (pydantic)."""
import ipaddress
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")


class OnboardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ip_address: str
    port: int | None = Field(default=None, ge=1, le=65535)

    @field_validator("ip_address")
    @classmethod
    def _valid_ip(cls, value: str) -> str:
        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            raise ValueError("must be a valid IPv4 or IPv6 address") from None


class DeviceUpdate(BaseModel):
    """Editable device configuration. All fields optional (partial update)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=64)
    mac_address: str | None = None
    ssid: str | None = Field(default=None, min_length=1, max_length=32)
    vlan_id: int | None = Field(default=None, ge=1, le=4094)
    location: str | None = Field(default=None, max_length=128)
    device_type: Literal["access_point", "switch", "router", "gateway"] | None = None
    # Declared only so that we can give a clear error if a client sends it.
    ip_address: str | None = None

    @field_validator("ip_address")
    @classmethod
    def _ip_immutable(cls, value):
        if value is not None:
            raise ValueError("the management IP address is immutable after onboarding")
        return value

    @field_validator("mac_address")
    @classmethod
    def _valid_mac(cls, value):
        if value is None:
            return value
        if not _MAC_RE.match(value):
            raise ValueError("must look like aa:bb:cc:dd:ee:ff")
        return value.replace("-", ":").lower()

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.changes():
            raise ValueError("at least one configuration field must be provided")
        return self

    def changes(self) -> dict:
        return self.model_dump(exclude_none=True, exclude={"ip_address"})
