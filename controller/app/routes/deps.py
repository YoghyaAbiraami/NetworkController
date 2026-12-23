from fastapi import Request

from app.services.device_service import DeviceService


def get_service(request: Request) -> DeviceService:
    return request.app.state.components.service
