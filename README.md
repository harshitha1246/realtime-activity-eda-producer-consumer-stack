# Real-Time Event-Driven Activity Tracker

A production-style event-driven backend using FastAPI, RabbitMQ, MySQL, and Redis.

## What This Implements

- `POST /activities` producer endpoint with HTTP `202 Accepted`
- Message queue publishing via RabbitMQ
- Independent consumer process with manual ACK/NACK
- Idempotent event processing using `processed_events` unique constraint
- Consistent DB schema in `config/db_schema.sql`
- Redis list-based caching for:
  - Per-user recent activities (`user_activities:{user_id}`)
  - Global recent activities (`recent_activities`)
- Persistent table: `user_activities` with indexes on `user_id` and `timestamp`
- Query APIs:
  - `GET /users/{user_id}/activities?limit=10`
  - `GET /activities/recent?limit=10`
- Cache-first retrieval with DB fallback and cache population on miss
- Docker Compose orchestration with health checks for API, Consumer, MySQL, RabbitMQ, Redis
- Unit and integration tests with `pytest`

## Architecture

1. Client sends activity to API (`POST /activities`)
2. API validates payload and publishes message to RabbitMQ
3. Consumer receives message and processes exactly-once (idempotent)
4. Consumer writes to MySQL and updates Redis recent-activity caches
5. Query APIs read from Redis first, then MySQL on cache miss

## Project Structure

```text
api_service/
  main.py
  models.py
  routes.py
  database.py
  services/
    event_publisher.py
    activity_service.py
consumer_service/
  app.py
  services/
    event_processor.py
    cache_manager.py
    retry.py
config/
  db_schema.sql
tests/
  unit/
  integration/
docker-compose.yml
openapi.yaml
```

## Setup

1. Create env file:

```bash
cp .env.example .env
```

2. Start stack:

```bash
docker compose up --build
```

3. API docs:

- Live Swagger UI: `http://localhost:8000/docs`
- Static OpenAPI file: `openapi.yaml`

## API Examples

### Queue an activity

```bash
curl -X POST http://localhost:8000/activities \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-123",
    "activity_type": "login",
    "timestamp": "2026-03-09T10:30:00Z",
    "details": {"ip": "192.168.1.10"}
  }'
```

### Query user activities

```bash
curl "http://localhost:8000/users/user-123/activities?limit=5"
```

### Query global recent activities

```bash
curl "http://localhost:8000/activities/recent?limit=5"
```

## Testing

Install local test dependencies and run:

```bash
pip install -r requirements-dev.txt
pip install -r api_service/requirements.txt
pip install -r consumer_service/requirements.txt
pytest -q
```

### Live End-to-End Integration Test

This test validates the full runtime pipeline: API -> RabbitMQ -> Consumer -> MySQL/Redis.

1. Ensure the stack is running:

```bash
docker compose up --build -d
```

2. Run live integration test:

```bash
RUN_LIVE_INTEGRATION=1 pytest -q tests/integration/test_e2e_live_stack.py
```

For PowerShell:

```powershell
$env:RUN_LIVE_INTEGRATION = "1"
pytest -q tests/integration/test_e2e_live_stack.py
```

What it checks:

- Validation errors return HTTP 400
- `POST /activities` returns 202
- Duplicate `event_id` does not create duplicate persisted activities
- `GET /users/{user_id}/activities` and `GET /activities/recent` return the newly processed event

## Notes on Reliability

- API publisher retries RabbitMQ connections
- Consumer retries startup dependencies (DB/Redis/RabbitMQ)
- Consumer uses idempotency guard (`processed_events`) to avoid duplicate writes
- Consumer uses manual acknowledgments; failures are requeued
