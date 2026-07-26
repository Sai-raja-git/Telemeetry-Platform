"""
FastAPI application entrypoint.

Routes are intentionally thin: they parse/validate input (via Pydantic),
delegate to the rule engine and storage layer, and shape the response.
Business logic lives in rules.py and storage.py so it can be unit
tested without spinning up the HTTP layer at all.
"""
import logging
import os

from fastapi import FastAPI, HTTPException

from .models import TelemetryReading, DeviceStatus
from . import rules
from .storage import Store, InMemoryStore, MongoStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("telemetry")

app = FastAPI(title="Device Telemetry and Alerting Platform")
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Storage backend is selected via env var so tests / local dev can use
# the in-memory store, and Docker/prod can point at real MongoDB.
_store: Store
_mongo_uri = os.getenv("MONGO_URI")
if _mongo_uri:
    logger.info("Using MongoDB store")
    _store = MongoStore(_mongo_uri)
else:
    logger.info("Using in-memory store (set MONGO_URI to use MongoDB)")
    _store = InMemoryStore()


def get_store() -> Store:
    """Returns the active store. Tests don't need FastAPI's
    dependency_overrides mechanism -- they swap the module-level
    _store directly instead."""
    return _store


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/telemetry", status_code=201)
def ingest_telemetry(reading: TelemetryReading) -> dict:
    reading = reading.with_server_timestamp()
    logger.info("Received reading from %s", reading.device_id)

    store = get_store()
    store.save_reading(reading)

    alerts = rules.evaluate(reading)
    if alerts:
        logger.warning(
            "Device %s raised %d alert(s): %s",
            reading.device_id,
            len(alerts),
            [a.rule for a in alerts],
        )
        store.save_alerts(alerts)

    return {"received": True, "alerts_raised": len(alerts)}


@app.get("/devices/{device_id}/status", response_model=DeviceStatus)
def get_device_status(device_id: str) -> DeviceStatus:
    store = get_store()
    reading = store.get_latest_reading(device_id)
    if reading is None:
        raise HTTPException(status_code=404, detail=f"No data for device '{device_id}'")

    alerts = store.get_active_alerts(device_id)
    return DeviceStatus(device_id=device_id, last_reading=reading, active_alerts=alerts)


@app.get("/devices")
def list_devices() -> dict:
    store = get_store()
    return {"device_ids": store.list_device_ids()}
