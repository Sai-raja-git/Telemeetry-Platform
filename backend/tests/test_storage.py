from datetime import datetime, timezone
from app.models import TelemetryReading, Alert
from app.storage import InMemoryStore


def make_reading(device_id="device-1") -> TelemetryReading:
    return TelemetryReading(
        device_id=device_id,
        temperature_c=25.0,
        cpu_percent=30.0,
        battery_percent=70.0,
        timestamp=datetime.now(timezone.utc),
    )


def test_save_and_get_latest_reading():
    store = InMemoryStore()
    reading = make_reading()
    store.save_reading(reading)
    assert store.get_latest_reading("device-1") == reading


def test_get_latest_reading_returns_none_when_missing():
    store = InMemoryStore()
    assert store.get_latest_reading("unknown-device") is None


def test_newer_reading_overwrites_older_one():
    store = InMemoryStore()
    store.save_reading(make_reading())
    newer = make_reading()
    newer.temperature_c = 99.0
    store.save_reading(newer)
    assert store.get_latest_reading("device-1").temperature_c == 99.0


def test_save_and_get_alerts():
    store = InMemoryStore()
    alert = Alert(
        device_id="device-1",
        rule="high_temperature",
        message="too hot",
        severity="critical",
        timestamp=datetime.now(timezone.utc),
    )
    store.save_alerts([alert])
    assert store.get_active_alerts("device-1") == [alert]


def test_list_device_ids():
    store = InMemoryStore()
    store.save_reading(make_reading("device-1"))
    store.save_reading(make_reading("device-2"))
    assert set(store.list_device_ids()) == {"device-1", "device-2"}
