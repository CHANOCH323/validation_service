# lakeFS Validation Service

FastAPI microservice invoked by lakeFS **pre-commit** hooks. Blocks commits that fail config-driven checks (schema, file structure, regex, ranges, NER format, etc.).

## Quick start

```powershell
cd validation_service
copy .env.example .env
# Edit .env — set LAKEFS_HOST and credentials

pip install -r requirements.txt
python -m validation_service.main
```

Service listens on `http://localhost:8080` (override with `VALIDATION_PORT`).

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VALIDATION_HOST` | `0.0.0.0` | Bind host |
| `VALIDATION_PORT` | `8080` | Bind port |
| `VALIDATION_LOG_LEVEL` | `INFO` | Logging level |
| `VALIDATION_LOG_JSON` | `false` | JSON log format |
| `VALIDATION_REGISTRY_PATH` | `./registry` | Profile JSON directory (or `s3://…`) |
| `VALIDATION_PROFILE_METADATA_KEY` | `profile` | Commit metadata key |
| `VALIDATION_REGISTRY_API_KEY` | — | Protects `POST /registry/profiles` |
| `LAKEFS_HOST` | `http://localhost:8000` | lakeFS API endpoint |
| `LAKEFS_ACCESS_KEY_ID` | — | lakeFS access key |
| `LAKEFS_SECRET_ACCESS_KEY` | — | lakeFS secret key |

Also accepts `LAKEFS_USERNAME` / `LAKEFS_PASSWORD` as aliases.

## lakeFS hook setup

1. Copy `examples/_lakefs_actions/validate_on_commit.yaml` into your lakeFS repo as `_lakefs_actions/validate_on_commit.yaml`.
2. Set `properties.url` to your service URL, e.g. `http://validation-service:8080/webhook/validate`.
3. On commit, lakeFS sends a webhook; the service reads `commit_metadata.profile` and runs the matching registry profile.

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/registry/profiles` | List registered profile IDs |
| `POST` | `/registry/profiles` | Register/update a profile (optional API key) |
| `POST` | `/webhook/validate` | lakeFS pre-commit hook |
| `POST` | `/validate` | Manual/debug validation |

## Docker

```powershell
docker compose up validation-service --build
```

(from the `lakeFS` repo root, see `docker-compose.yml`).
