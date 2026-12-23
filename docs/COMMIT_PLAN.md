# Suggested daily commits

The code is complete, but your commit history should show the incremental build. Reset to an empty repo,
then add the files day by day (a few commits per day is better than one). Use your real dates.

| Day | Files to add | Example message |
|-----|--------------|-----------------|
| 1 | `.gitignore`, `.dockerignore`, `README.md` (skeleton), `Makefile`, folder layout, `docker-compose.yml` (controller + network only) | `chore: initial repo structure and docker network` |
| 2 | `controller/app/{config,logging_setup,domain,errors,db,main}.py`, `repositories/`, `routes/` | `feat(controller): FastAPI app, SQLite schema and CRUD endpoints` |
| 3 | `schemas.py`, `controller/tests/test_validation.py`, `test_repository.py` | `test(controller): validation and repository unit tests` |
| 4 | `proto/device.proto`, `device/` | `feat(device): gRPC device server with SQLite storage` |
| 5 | `grpc_client/`, `services/device_service.py` (onboard), controller Dockerfile stub generation | `feat(controller): gRPC client and device onboarding` |
| 6 | config push / sync in `device_service.py`, `test_api.py` | `feat(controller): push configuration and track sync status` |
| 7 | `frontend/` | `feat(frontend): React dashboard with onboarding, edit and details` |
| 8 | `services/monitor_service.py`, `test_monitoring.py` | `feat(controller): periodic Echo monitoring, history and auto re-sync` |
| 9 | full `docker-compose.yml`, `.env.example`, README finish | `chore: compose integration and documentation` |
| 10 | bug fixes from end-to-end run | `fix: ...` |
