"""REST routes for devices. Thin: validation in, service call, JSON out."""
from fastapi import APIRouter, Depends, Response

from app.domain import SyncStatus
from app.routes.deps import get_service
from app.schemas import DeviceUpdate, OnboardRequest
from app.services.device_service import DeviceService

router = APIRouter(prefix="/api", tags=["devices"])


@router.get("/devices")
def list_devices(service: DeviceService = Depends(get_service)):
    return service.list_devices()


@router.post("/devices", status_code=201)
async def onboard_device(body: OnboardRequest, service: DeviceService = Depends(get_service)):
    return await service.onboard(body.ip_address, body.port)


@router.get("/devices/{device_id}")
def get_device(device_id: int, service: DeviceService = Depends(get_service)):
    return service.get_device(device_id)


@router.put("/devices/{device_id}")
@router.put("/devices/{device_id}/config")
async def update_device(
    device_id: int,
    body: DeviceUpdate,
    response: Response,
    service: DeviceService = Depends(get_service),
):
    """Store the desired config and push it. 202 means: stored, but the device is out of sync."""
    device = await service.update_config(device_id, body.changes())
    if device["sync_status"] != SyncStatus.SYNCED:
        response.status_code = 202
    return device


@router.delete("/devices/{device_id}", status_code=204)
def delete_device(device_id: int, service: DeviceService = Depends(get_service)):
    service.delete(device_id)
    return Response(status_code=204)


@router.get("/devices/{device_id}/config")
async def get_config(device_id: int, service: DeviceService = Depends(get_service)):
    return await service.get_config(device_id)


@router.get("/devices/{device_id}/history")
def get_history(device_id: int, service: DeviceService = Depends(get_service)):
    return service.history(device_id)


@router.get("/summary")
def get_summary(service: DeviceService = Depends(get_service)):
    return service.summary()
