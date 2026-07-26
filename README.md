# Device Telemetry and Alerting Platform

A small end-to-end system: a simulated device (C++) generates telemetry
readings and sends them to a backend (Python/FastAPI), which evaluates
alert rules and stores results in MongoDB.

See [docs/architecture.md](docs/architecture.md) for a diagram and data flow.

## Components

**`device/`** — C++ client that simulates a device.
- Generates temperature, CPU, and battery readings (with occasional simulated anomalies)
- Sends them via HTTP POST using libcurl
- Retries failed sends with exponential backoff
- Unit tests for JSON serialization and failure handling

**`backend/`** — FastAPI service.
- `POST /telemetry` — ingest a reading, run it through alert rules, store it
- `GET /devices/{device_id}/status` — latest reading + active alerts for a device
- `GET /devices` — list known device IDs
- `GET /health` — liveness check
- Alert rules: high temperature, low battery, high CPU (see `backend/app/rules.py`)
- Pluggable storage: `InMemoryStore` for tests, `MongoStore` for real use

## Running it

### With Docker Compose (recommended)

```bash
docker compose up --build
```

This starts MongoDB, the backend on `http://localhost:8000`, and the
simulated device sending readings every 5 seconds.

### Locally, without Docker

Backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Device client (needs `cmake` and `libcurl4-openssl-dev` installed):
```bash
cd device
cmake -B build && cmake --build build
./build/telemetry_device --url http://localhost:8000 --device-id demo-1 --interval 5 --count 20
```

## Running the tests

Backend:
```bash
cd backend
pytest tests/ -v
```

Device client:
```bash
cd device/build
./telemetry_client_tests
```

Both suites also run automatically in CI on every push and pull request
(see `.github/workflows/ci.yml`).

## Example requests

```bash
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{"device_id": "sensor-1", "temperature_c": 92.0, "cpu_percent": 40, "battery_percent": 60}'

curl http://localhost:8000/devices/sensor-1/status
```

## Design notes

- **Storage abstraction**: `backend/app/storage.py` defines a `Store` protocol so unit tests run against an in-memory fake instead of a real database. Set `MONGO_URI` to switch to MongoDB.
- **Alert rules are pure functions**: `backend/app/rules.py` keeps each rule independent and testable, so adding a new rule doesn't touch the route handlers.
- **Retry/backoff lives in the device client**: `device/telemetry_client.cpp` retries on both network failures and non-2xx responses, with exponential backoff between attempts.

## Possible extensions

- Swap `MongoStore` for a `DynamoStore` (useful if targeting AWS-heavy roles — same `Protocol` interface applies)
- Add authentication on the ingest endpoint
- Add a small dashboard (even a static HTML page polling `/devices`) to visualize status
