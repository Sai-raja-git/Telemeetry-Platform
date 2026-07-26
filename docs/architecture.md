# Architecture

```
Device client (C++)  --POST /telemetry-->  Backend API (FastAPI)
   retries + backoff                              |
                                                   v
                                          Alert rules (temp/battery/CPU)
                                                   |
                                                   v
                                              MongoDB (readings + alerts)
                                                   ^
                                                   |
                                     Client / UI --GET /devices/{id}/status
```

**Flow**

1. The device client generates or reads a telemetry reading (temperature, CPU, battery) and POSTs it as JSON to the backend. If the request fails (network error or non-2xx response), it retries with exponential backoff up to a configurable retry limit.
2. The backend validates the payload (Pydantic), timestamps it if the device didn't, and stores the latest reading per device.
3. The reading is run through the alert rule engine (`rules.py`). Any triggered rules (e.g. high temperature, low battery) are persisted as alerts.
4. A separate client (or the same device, or a dashboard) can call `GET /devices/{device_id}/status` to retrieve the latest reading plus any active alerts for that device.

**Why this shape**

- The rule engine and storage layer are decoupled from the HTTP layer (`main.py` just wires them together), so both can be unit tested without spinning up a server.
- `Store` is a `Protocol`, not a concrete class, so tests run against `InMemoryStore` and production runs against `MongoStore` — same interface, no test dependency on a live database.
