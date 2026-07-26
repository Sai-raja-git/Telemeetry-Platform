from datetime import datetime, timezone
from app.models import TelemetryReading
from app.rules import evaluate


def make_reading(**overrides) -> TelemetryReading:
    defaults = dict(
        device_id="device-1",
        temperature_c=20.0,
        cpu_percent=10.0,
        battery_percent=80.0,
        timestamp=datetime.now(timezone.utc),
    )
    defaults.update(overrides)
    return TelemetryReading(**defaults)


def test_normal_reading_raises_no_alerts():
    reading = make_reading()
    assert evaluate(reading) == []


def test_high_temperature_raises_critical_alert():
    reading = make_reading(temperature_c=95.0)
    alerts = evaluate(reading)
    assert len(alerts) == 1
    assert alerts[0].rule == "high_temperature"
    assert alerts[0].severity == "critical"


def test_low_battery_raises_warning_alert():
    reading = make_reading(battery_percent=5.0)
    alerts = evaluate(reading)
    assert len(alerts) == 1
    assert alerts[0].rule == "low_battery"
    assert alerts[0].severity == "warning"


def test_high_cpu_raises_warning_alert():
    reading = make_reading(cpu_percent=95.0)
    alerts = evaluate(reading)
    assert len(alerts) == 1
    assert alerts[0].rule == "high_cpu"


def test_multiple_conditions_raise_multiple_alerts():
    reading = make_reading(temperature_c=95.0, battery_percent=5.0)
    alerts = evaluate(reading)
    rule_names = {a.rule for a in alerts}
    assert rule_names == {"high_temperature", "low_battery"}


def test_boundary_value_triggers_alert():
    # Rules use >=/<=, so the exact threshold should trigger, not just past it.
    reading = make_reading(temperature_c=80.0)
    alerts = evaluate(reading)
    assert len(alerts) == 1
