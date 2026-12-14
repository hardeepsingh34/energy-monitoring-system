from fastapi import APIRouter, Request
from fastapi import HTTPException

from app.schemas.device import ManualDeviceRegistration

from app.discovery.network_interfaces import (
    NetworkInterfaceManager
)


router = APIRouter(
    prefix="/api"
)


@router.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "service": "Industrial IoT Platform"
    }


@router.get("/network/interfaces")
async def get_network_interfaces():

    interfaces = (
        NetworkInterfaceManager.get_interfaces()
    )

    return {
        "total_interfaces": len(interfaces),
        "interfaces": interfaces
    }


@router.post("/devices/scan")
async def scan_devices(request: Request):

    device_manager = (
        request.app.state.device_manager
    )

    result = (
        await device_manager.scan_virtual_devices()
    )

    return result

@router.post("/devices/register")
async def register_device(
    payload: ManualDeviceRegistration,
    request: Request
):

    device_manager = request.app.state.device_manager

    try:

        device = await device_manager.register_manual_device(
            ip_address=str(payload.ip_address),
            port=payload.port,
            unit_id=payload.unit_id,
            manufacturer=payload.manufacturer,
            model_name=payload.model_name
        )

        return {
            "success": True,
            "message": "Device registered successfully",
            "device": device
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except ConnectionError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )
    
@router.get("/devices")
async def get_devices(request: Request):

    device_manager = (
        request.app.state.device_manager
    )

    devices = (
        device_manager.get_registered_devices()
    )

    return {
        "total_devices": len(devices),
        "devices": devices
    }


@router.get("/drivers")
async def get_drivers(request: Request):

    registry = (
        request.app.state.driver_registry
    )

    drivers = registry.get_all_drivers()

    return {
        "total_drivers": len(drivers),
        "drivers": drivers
    }


@router.get("/readings/latest")
async def get_latest_readings(request: Request):

    collector = (
        request.app.state.data_collector
    )

    snapshot = collector.get_latest_snapshot()

    if snapshot is None:

        return {
            "status": "waiting_for_data",
            "devices": []
        }

    return snapshot

@router.get("/database/status")
async def get_database_status(request: Request):

    database_logger = (
        request.app.state.database_logger
    )

    return database_logger.get_status()

@router.get("/devices/restoration/status")
async def get_restoration_status(request: Request):

    return request.app.state.restoration_summary

@router.get("/system/status")
async def get_system_status(request: Request):

    collector = (
        request.app.state.data_collector
    )

    manager = (
        request.app.state.connection_manager
    )

    devices = manager.get_latest_data()

    online_devices = sum(
        device["status"] == "online"
        for device in devices
    )

    collector_running = bool(
        collector.running
        and collector.task
        and not collector.task.done()
    )

    return {
        "collector_running": collector_running,

        "polling_interval": (
            collector.polling_interval
        ),

        "cycle_count": collector.cycle_count,

        "cycle_time_ms": collector.cycle_time_ms,

        "total_devices": len(devices),

        "online_devices": online_devices,

        "offline_devices": (
            len(devices) - online_devices
        )
    }