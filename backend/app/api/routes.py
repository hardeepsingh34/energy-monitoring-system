from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Depends
)

from app.schemas.device import ManualDeviceRegistration

from app.discovery.network_interfaces import (
    NetworkInterfaceManager
)

from app.models.user import User

from app.core.permissions import require_permissions

from app.core.permission_constants import Permissions


router = APIRouter(
    prefix="/api"
)


# ==========================================
# HEALTH CHECK
# Public endpoint
# ==========================================

@router.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "service": "Industrial IoT Platform"
    }


# ==========================================
# NETWORK INTERFACES
# Permission: meter.discover
# ==========================================

@router.get("/network/interfaces")
async def get_network_interfaces(
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_DISCOVER
        )
    )
):

    interfaces = (
        NetworkInterfaceManager.get_interfaces()
    )

    return {
        "total_interfaces": len(interfaces),
        "interfaces": interfaces
    }


# ==========================================
# SCAN DEVICES
# Permission: meter.discover
# ==========================================

@router.post("/devices/scan")
async def scan_devices(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_DISCOVER
        )
    )
):

    device_manager = (
        request.app.state.device_manager
    )

    result = (
        await device_manager.scan_virtual_devices()
    )

    return result


# ==========================================
# REGISTER DEVICE
# Permission: meter.register
# ==========================================

@router.post("/devices/register")
async def register_device(
    payload: ManualDeviceRegistration,
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_REGISTER
        )
    )
):

    device_manager = (
        request.app.state.device_manager
    )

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


# ==========================================
# GET REGISTERED DEVICES
# Permission: meter.view
# ==========================================

@router.get("/devices")
async def get_devices(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_VIEW
        )
    )
):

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


# ==========================================
# GET AVAILABLE DRIVERS
# Permission: meter.register
# ==========================================

@router.get("/drivers")
async def get_drivers(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_REGISTER
        )
    )
):

    registry = (
        request.app.state.driver_registry
    )

    drivers = registry.get_all_drivers()

    return {
        "total_drivers": len(drivers),
        "drivers": drivers
    }


# ==========================================
# GET LATEST METER READINGS
# Permission: meter.view
# ==========================================

@router.get("/readings/latest")
async def get_latest_readings(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.METER_VIEW
        )
    )
):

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


# ==========================================
# DATABASE LOGGER STATUS
# Permission: settings.view
# ==========================================

@router.get("/database/status")
async def get_database_status(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_VIEW
        )
    )
):

    database_logger = (
        request.app.state.database_logger
    )

    return database_logger.get_status()


# ==========================================
# DEVICE RESTORATION STATUS
# Permission: settings.view
# ==========================================

@router.get("/devices/restoration/status")
async def get_restoration_status(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.SETTINGS_VIEW
        )
    )
):

    return request.app.state.restoration_summary


# ==========================================
# SYSTEM STATUS
# Permission: dashboard.view
# ==========================================

@router.get("/system/status")
async def get_system_status(
    request: Request,
    current_user: User = Depends(
        require_permissions(
            Permissions.DASHBOARD_VIEW
        )
    )
):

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