"""
Data models for the telemetry platform.

We keep these separate from the FastAPI route handlers so the schema
can be reused by tests, the DB layer, and (later) any other consumer
without dragging in FastAPI itself.
"""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class TelemetryReading(BaseModel):
    """A single reading sent up by a device."""

    device_id: str = Field(..., description="Unique identifier for the device")
    temperature_c: float = Field(..., description="Temperature in Celsius")
    cpu_percent: float = Field(..., ge=0, le=100, description="CPU utilization percent")
    battery_percent: float = Field(..., ge=0, le=100, description="Battery level percent")
    timestamp: Optional[datetime] = Field(
        default=None,
        description="When the reading was taken on the device. Server fills this in if omitted.",
    )

    def with_server_timestamp(self) -> "TelemetryReading":
        """Return a copy with timestamp set, if the device didn't provide one."""
        if self.timestamp is not None:
            return self
        return self.model_copy(update={"timestamp": datetime.now(timezone.utc)})


class Alert(BaseModel):
    """An alert raised by evaluating a reading against our rules."""

    device_id: str
    rule: str
    message: str
    severity: str  # "warning" | "critical"
    timestamp: datetime


class DeviceStatus(BaseModel):
    """Most recent known state of a device, returned by the status endpoint."""

    device_id: str
    last_reading: TelemetryReading
    active_alerts: list[Alert] = Field(default_factory=list)
