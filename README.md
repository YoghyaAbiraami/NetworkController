# Network Device Controller & Monitoring

A simplified WLAN controller: a React dashboard + FastAPI controller that
onboards, configures and monitors 5 simulated network devices over **gRPC / Protocol Buffers**,
all running with Docker Compose on one host.

Demo video
This is a demo video of the project:https://drive.google.com/file/d/1HtlHyo--ifTEpsEdsxNGf4uJEYEGmVeR/view?usp=share_link

## Quick start

Requirements: Docker with Compose v2. Nothing else.

```bash
docker compose up --build
```

| What | Where |
|------|-------|
| React dashboard | http://localhost:3000 |
| Controller REST API + Swagger UI | http://localhost:8000/docs |
| Controller health | http://localhost:8000/healthz |

Optional: `cp .env.example .env` and set `MONITOR_INTERVAL_SECONDS=10` for a faster demo
(offline detection then takes ~20 s instead of ~2 min).

### Device IPs (static, on the `172.28.0.0/24` bridge network)

| Container | DEVICE_ID | IP | Type |
|-----------|-----------|----|------|
| netctl-device-1 | ap-01 | 172.28.0.21 | access_point |
| netctl-device-2 | ap-02 | 172.28.0.22 | access_point |
| netctl-device-3 | ap-03 | 172.28.0.23 | access_point |
| netctl-device-4 | sw-01 | 172.28.0.24 | switch |
| netctl-device-5 | rt-01 | 172.28.0.25 | router |

Controller: `172.28.0.10`, frontend: `172.28.0.11`. If that subnet clashes with something on your
machine, change the subnet and the `ipv4_address` values in `docker-compose.yml`.

## Architecture

```
 Browser ──REST──> nginx (frontend:3000) ──/api──> Controller (FastAPI :8000) ──gRPC──> device-1..5 (:50051)
                                                    │  SQLite (controller_data)           │  SQLite (deviceN_data)
                                                    └─ background monitor (Echo / 60 s)   └─ identity, config, version
```

Controller layers (`controller/app/`), the starting point for the Task 3 MVC refactor:

| Layer | Path | Responsibility |
|-------|------|----------------|
| Routes | `routes/` | HTTP in/out, status codes |
| Schemas | `schemas.py` | request validation |
| Services | `services/device_service.py`, `monitor_service.py` | business logic, sync, monitoring |
| Repository | `repositories/` | all SQL |
| gRPC client | `grpc_client/` | the only code that touches protobuf |

Devices (`device/app/`): `service.py` (gRPC servicer), `database.py` (SQLite), `server.py` (entry point).
The shared contract is `proto/device.proto`. **Stubs are generated during the Docker build and are not in Git.**

### Behaviour worth knowing

- **Onboarding:** `POST /api/devices {"ip_address": "..."}` does a `GetDeviceInfo` handshake. Same IP or same
  `DEVICE_ID` gives `409`. Unreachable IP gives `502` (or `504` on timeout) with a JSON error, quickly.
- **Config push:** the desired config is saved first, then pushed with `ApplyConfiguration`. Success gives `200` and
  `synced`. Failure gives `202` and `out_of_sync`, and the desired config is kept.
- **Management IP is immutable** after onboarding. Sending `ip_address` in a PUT returns `422`.
- **Health:** every `MONITOR_INTERVAL_SECONDS` the controller sends `Echo` to all devices concurrently
  (timeout `ECHO_TIMEOUT_SECONDS`). Two consecutive failures mark a device `offline` (and sync status
  `device_unreachable`). Each status change is stored in `status_history`.
- **Auto re-sync:** when an echo succeeds and the device is not `synced` (or reports a different config version
  than the controller last confirmed), the controller re-pushes the desired config.
- **Config versions:** the device increments its version only when the config actually changes, so repeated
  pushes are idempotent.
- Errors always look like `{"error": {"code": "...", "message": "...", "details": ...}}`.

### Environment variables

Controller: `DB_PATH`, `DEVICE_GRPC_PORT`, `MONITOR_ENABLED`, `MONITOR_INTERVAL_SECONDS`, `ECHO_TIMEOUT_SECONDS`,
`RPC_TIMEOUT_SECONDS`, `FAILURE_THRESHOLD`, `LOG_LEVEL`.
Device: `DEVICE_ID` (required), `DEVICE_NAME`, `DEVICE_TYPE`, `LOCATION`, `SSID`, `VLAN_ID`, `MAC_ADDRESS`,
`GRPC_PORT`, `DB_PATH`, `FIRMWARE_VERSION`, `LOG_LEVEL`.

## Tests

```bash
make test
# or
docker compose build controller device-1
docker compose run --rm --no-deps controller pytest -q
docker compose run --rm --no-deps device-1 pytest -q
```

- Unit: validation, repository CRUD, API (`test_validation.py`, `test_repository.py`, `test_api.py`)
- Integration: real gRPC calls and a full outage/recovery scenario (`test_api.py`, `test_monitoring.py`)

## Demo script (section 7 of the task)

```bash
docker compose up --build                       # 1. everything starts
# 2. In the UI onboard 172.28.0.21 ... 172.28.0.25, then try 172.28.0.99 (fails cleanly)
# 3. Inspect the controller DB
docker compose exec controller python -c "import sqlite3;print(sqlite3.connect('/data/controller.db').execute('select id,device_id,ip_address,status,sync_status from devices').fetchall())"
# 4/5. Edit SSID/VLAN in the UI ("Save & push"), open Details for controller vs live copy
# 6. Inspect the device DB
docker compose exec device-1 python -c "import sqlite3;print(sqlite3.connect('/data/device.db').execute('select ssid,vlan_id,version from config').fetchall())"
# 7. Echo traffic
docker compose logs -f controller device-1       # JSON logs: "echo failed"/"echo" lines
# 8. Offline detection
docker stop netctl-device-3                      # offline after 2 failed echoes
#    (optional: edit its SSID while stopped -> shows "out of sync")
# 9. Recovery + automatic re-sync
docker start netctl-device-3
# 10. git log --oneline
```

Wipe all data: `docker compose down -v`.

## Known limitations

- No authentication, TLS or mTLS on REST or gRPC (plain-text gRPC inside the Docker network).
- One channel per RPC, which is fine for 5 devices but not for thousands.
- SQLite with per-call connections is used for simplicity. Concurrency is fine at this scale only.
- Monitoring runs in the API process; running multiple controller replicas would duplicate checks.
- Device configuration is simulated: nothing actually changes in the container's networking.
- The UI polls every 5 s rather than using websockets.

## Git workflow

Commit every day with a meaningful message. A suggested per-day breakdown is in `docs/COMMIT_PLAN.md`.
