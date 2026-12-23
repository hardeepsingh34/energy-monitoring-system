from contextlib import asynccontextmanager
from app.api.consumption_routes import router as consumption_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.websocket.routes import router as websocket_router
from app.database import init_db, close_db
from app.services.device_restorer import DeviceRestorer
from app.config import settings
from app.api.history_routes import router as history_router
from app.api.dashboard_routes import router as dashboard_router
from app.services.database_logger import DatabaseLogger
from app.api.analytics_routes import router as analytics_router
from app.api.export_routes import router as export_router
from app.services.alert_engine import AlertEngine
from app.logging_config import setup_logging
from app.api.demand_settings_routes import (
    router as demand_settings_router,
)
from app.api.master_dashboard_routes import (
    router as master_dashboard_router
)
from app.api.alert_routes import router as alert_router
from app.api.hierarchy_routes import (
    router as hierarchy_router,
)
from app.api.power_quality_routes import (
    router as power_quality_router
)
from app.api.group_analytics_routes import (
    router as group_analytics_router,
)
from app.api.routes import router

from app.drivers.driver_registry import (
    DriverRegistry
)

from app.services.connection_manager import (
    ConnectionManager
)

from app.services.data_collector import (
    DataCollector
)

from app.services.device_manager import (
    DeviceManager
)
from app.api.energy_performance_routes import (
    router as energy_performance_router,
)
from app.api.shift_routes import (
    router as shift_router,
)
from app.api.shift_analytics_routes import (
    router as shift_analytics_router,
)
from app.api.shift_performance_routes import (
    router as shift_performance_router,
)
from app.api.auth_routes import (
    router as auth_router
)
from app.api.rbac_test_routes import (
    router as rbac_test_router
)
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.api.user_routes import router as user_router
from app.api.alert_rule_routes import (
    router as alert_rule_router,
)

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("\nStarting Industrial IoT Platform...")

    driver_registry = DriverRegistry()

    connection_manager = ConnectionManager(
        max_concurrent=20,
        max_retry_delay=30
    )

    data_collector = DataCollector(
        connection_manager=connection_manager,
        polling_interval=1.0
    )

    alert_engine = AlertEngine(data_collector)
    app.state.alert_engine = alert_engine

    device_manager = DeviceManager(
        driver_registry=driver_registry,
        connection_manager=connection_manager
    )

    database_logger = DatabaseLogger(
        data_collector=data_collector,
        logging_interval=settings.DB_LOG_INTERVAL
    )

    device_restorer = DeviceRestorer(
        driver_registry=driver_registry,
        connection_manager=connection_manager
    )

    app.state.driver_registry = driver_registry

    app.state.connection_manager = connection_manager

    app.state.data_collector = data_collector

    app.state.device_manager = device_manager

    app.state.database_logger = database_logger

    app.state.device_restorer = device_restorer

    try:

        await init_db()

        # Restore devices before starting collection

        restoration_summary = (
            await device_restorer.restore_devices()
        )

        app.state.restoration_summary = (
            restoration_summary
        )

        await data_collector.start()

        await database_logger.start()

        await alert_engine.start()
        
        print("Industrial IoT Platform started.")

        yield

    finally:

        print("Stopping Industrial IoT Platform...")
        
        await alert_engine.stop()
        
        await database_logger.stop()

        await data_collector.stop()

        await close_db()

        print("Industrial IoT Platform stopped.")
app = FastAPI(

    title="Industrial IoT Platform",

    description=(
        "Universal industrial energy meter "
        "discovery and monitoring system"
    ),

    version="1.0.0",

    lifespan=lifespan
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    errors = []

    for error in exc.errors():

        errors.append({
            "loc": list(error.get("loc", [])),
            "msg": error.get("msg", "Invalid input"),
            "type": error.get("type", "validation_error"),
        })

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
        headers={"Cache-Control": "no-store"},
    )
app.add_middleware(

    CORSMiddleware,

    allow_origins=settings.AUTH_ALLOWED_ORIGINS,

    allow_credentials=True,

    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],

    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-CSRF-Protection"
    ]

)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(router)
app.include_router(websocket_router)

logger = setup_logging()

app.include_router(history_router)
app.include_router(dashboard_router)
app.include_router(analytics_router)
app.include_router(consumption_router)
app.include_router(export_router)
app.include_router(alert_router)
app.include_router(hierarchy_router)
app.include_router(master_dashboard_router)
app.include_router(power_quality_router)
app.include_router(demand_settings_router)
app.include_router(group_analytics_router)
app.include_router(energy_performance_router)
app.include_router(shift_router)
app.include_router(shift_analytics_router)
app.include_router(shift_performance_router)
app.include_router(rbac_test_router)
app.include_router(alert_rule_router)

@app.get("/")
    
async def root():

    return {
        "application": "Industrial IoT Platform",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }