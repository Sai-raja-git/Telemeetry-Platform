"""
Alert rule engine.

Rules are plain functions: (TelemetryReading) -> Alert | None.
Keeping them as a list of small functions makes it trivial to add a new
rule later (e.g. "CPU sustained above 90% for 5 minutes") without
touching the route handler or the existing rules.
"""
from datetime import datetime, timezone
from .models import TelemetryReading, Alert

HIGH_TEMPERATURE_C = 80.0
LOW_BATTERY_PERCENT = 15.0
HIGH_CPU_PERCENT = 90.0


def check_high_temperature(reading: TelemetryReading) -> Alert | None:
    if reading.temperature_c >= HIGH_TEMPERATURE_C:
        return Alert(
            device_id=reading.device_id,
            rule="high_temperature",
            message=f"Temperature {reading.temperature_c:.1f}C exceeds threshold {HIGH_TEMPERATURE_C}C",
            severity="critical",
            timestamp=datetime.now(timezone.utc),
        )
    return None


def check_low_battery(reading: TelemetryReading) -> Alert | None:
    if reading.battery_percent <= LOW_BATTERY_PERCENT:
        return Alert(
            device_id=reading.device_id,
            rule="low_battery",
            message=f"Battery {reading.battery_percent:.1f}% at or below threshold {LOW_BATTERY_PERCENT}%",
            severity="warning",
            timestamp=datetime.now(timezone.utc),
        )
    return None


def check_high_cpu(reading: TelemetryReading) -> Alert | None:
    if reading.cpu_percent >= HIGH_CPU_PERCENT:
        return Alert(
            device_id=reading.device_id,
            rule="high_cpu",
            message=f"CPU {reading.cpu_percent:.1f}% at or above threshold {HIGH_CPU_PERCENT}%",
            severity="warning",
            timestamp=datetime.now(timezone.utc),
        )
    return None


# The order here is the order alerts will appear in for a single reading.
ALL_RULES = [check_high_temperature, check_low_battery, check_high_cpu]


def evaluate(reading: TelemetryReading) -> list[Alert]:
    """Run every rule against a reading and return any alerts raised."""
    alerts = []
    for rule in ALL_RULES:
        alert = rule(reading)
        if alert is not None:
            alerts.append(alert)
    return alerts
