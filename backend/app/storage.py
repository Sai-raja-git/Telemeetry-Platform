"""
Storage layer.

We define a small Store protocol so the route handlers don't care
whether they're talking to real MongoDB or an in-memory fake. This
is what lets the unit tests run fast and without a running database.
"""
from typing import Protocol
from .models import TelemetryReading, Alert


class Store(Protocol):
    def save_reading(self, reading: TelemetryReading) -> None: ...
    def save_alerts(self, alerts: list[Alert]) -> None: ...
    def get_latest_reading(self, device_id: str) -> TelemetryReading | None: ...
    def get_active_alerts(self, device_id: str) -> list[Alert]: ...
    def list_device_ids(self) -> list[str]: ...


class InMemoryStore:
    """Fake store used by unit tests and local dev without Docker/Mongo running."""

    def __init__(self) -> None:
        self._latest: dict[str, TelemetryReading] = {}
        self._alerts: dict[str, list[Alert]] = {}

    def save_reading(self, reading: TelemetryReading) -> None:
        self._latest[reading.device_id] = reading

    def save_alerts(self, alerts: list[Alert]) -> None:
        for alert in alerts:
            self._alerts.setdefault(alert.device_id, []).append(alert)

    def get_latest_reading(self, device_id: str) -> TelemetryReading | None:
        return self._latest.get(device_id)

    def get_active_alerts(self, device_id: str) -> list[Alert]:
        return self._alerts.get(device_id, [])

    def list_device_ids(self) -> list[str]:
        return list(self._latest.keys())


class MongoStore:
    """Real store backed by MongoDB. Only imports pymongo when actually used."""

    def __init__(self, uri: str, db_name: str = "telemetry") -> None:
        from pymongo import MongoClient  # local import: keeps pymongo optional for tests

        self._client = MongoClient(uri)
        self._db = self._client[db_name]
        self._readings = self._db["readings"]
        self._alerts = self._db["alerts"]

    def save_reading(self, reading: TelemetryReading) -> None:
        doc = reading.model_dump(mode="json")
        doc["_id"] = reading.device_id  # one doc per device = "latest reading"
        self._readings.replace_one({"_id": reading.device_id}, doc, upsert=True)

    def save_alerts(self, alerts: list[Alert]) -> None:
        if not alerts:
            return
        self._alerts.insert_many([a.model_dump(mode="json") for a in alerts])

    def get_latest_reading(self, device_id: str) -> TelemetryReading | None:
        doc = self._readings.find_one({"_id": device_id})
        if doc is None:
            return None
        doc.pop("_id", None)
        return TelemetryReading(**doc)

    def get_active_alerts(self, device_id: str) -> list[Alert]:
        docs = self._alerts.find({"device_id": device_id}).sort("timestamp", -1).limit(20)
        return [Alert(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]

    def list_device_ids(self) -> list[str]:
        return self._readings.distinct("_id")
