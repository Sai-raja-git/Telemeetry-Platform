import pytest
from fastapi.testclient import TestClient

from app import main
from app.storage import InMemoryStore


@pytest.fixture(autouse=True)
def fresh_store():
    """Give every test a clean in-memory store instead of sharing state."""
    main._store = InMemoryStore()
    yield
    main._store = InMemoryStore()


@pytest.fixture
def client():
    return TestClient(main.app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ingest_telemetry_normal_reading(client):
    payload = {
        "device_id": "device-1",
        "temperature_c": 22.0,
        "cpu_percent": 15.0,
        "battery_percent": 90.0,
    }
    response = client.post("/telemetry", json=payload)
    assert response.status_code == 201
    assert response.json() == {"received": True, "alerts_raised": 0}


def test_ingest_telemetry_triggers_alert(client):
    payload = {
        "device_id": "device-1",
        "temperature_c": 99.0,
        "cpu_percent": 15.0,
        "battery_percent": 90.0,
    }
    response = client.post("/telemetry", json=payload)
    assert response.status_code == 201
    assert response.json()["alerts_raised"] == 1


def test_ingest_telemetry_rejects_invalid_payload(client):
    # cpu_percent must be between 0 and 100
    payload = {
        "device_id": "device-1",
        "temperature_c": 22.0,
        "cpu_percent": 150.0,
        "battery_percent": 90.0,
    }
    response = client.post("/telemetry", json=payload)
    assert response.status_code == 422


def test_get_status_for_unknown_device_returns_404(client):
    response = client.get("/devices/does-not-exist/status")
    assert response.status_code == 404


def test_get_status_after_ingest(client):
    payload = {
        "device_id": "device-1",
        "temperature_c": 99.0,
        "battery_percent": 5.0,
        "cpu_percent": 20.0,
    }
    client.post("/telemetry", json=payload)

    response = client.get("/devices/device-1/status")
    assert response.status_code == 200
    body = response.json()
    assert body["device_id"] == "device-1"
    assert body["last_reading"]["temperature_c"] == 99.0
    assert len(body["active_alerts"]) == 2  # high temp + low battery


def test_list_devices(client):
    client.post("/telemetry", json={
        "device_id": "device-1", "temperature_c": 20, "cpu_percent": 10, "battery_percent": 80,
    })
    client.post("/telemetry", json={
        "device_id": "device-2", "temperature_c": 20, "cpu_percent": 10, "battery_percent": 80,
    })
    response = client.get("/devices")
    assert set(response.json()["device_ids"]) == {"device-1", "device-2"}
