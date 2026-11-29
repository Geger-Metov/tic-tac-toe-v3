# Backend

FastAPI + async SQLAlchemy + PostgreSQL + Redis + Celery. Python 3.15, managed with [uv](https://docs.astral.sh/uv/).

## Run locally

```bash
docker compose up -d db redis      # from the repository root
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn tic_tac_toe.main:app --reload --app-dir src
```

The single `.env` lives in the repository root (see `.env.example`); `JWT_SECRET_KEY` is required.
Swagger UI: http://localhost:8000/docs

## Tests and checks

```bash
uv run pytest --cov
uv run ruff check . && uv run ruff format --check . && uv run mypy src
```

Integration tests need PostgreSQL with migrations applied (`uv run alembic upgrade head`);
Redis is replaced by an in-memory fake (`tests/fake_redis.py`), whose behaviour is checked
against real Redis by `tests/integration/test_redis_contract.py` when Redis is available.

## Layout

```
src/tic_tac_toe/
├── domain/           models, service interfaces, exceptions (no framework imports)
├── datasource/       repositories, service implementations, mappers
├── infrastructure/   DB, Redis, JWT/login-limit config, Celery
├── web/              routes, request/response models, mappers
├── di/container.py   wiring
└── main.py           app factory
migrations/           Alembic
```

## API

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| POST | `/auth/signup` | – | Register |
| POST | `/auth/login` | – | Get access + refresh tokens (rate limited) |
| POST | `/auth/token/access`, `/auth/token/refresh` | – | Redeem a single-use refresh token for a new pair |
| GET | `/auth/me` | ✔ | Current user |
| POST | `/game` | ✔ | Create a game (`vs_computer: true/false`) |
| GET | `/game/available` | ✔ | Games waiting for a second player |
| GET | `/game/history` | ✔ | Your finished games |
| GET | `/game/{id}` | ✔ | A game (participants, or any user while it is waiting for a player) |
| POST | `/game/{id}/join` | ✔ | Join a waiting game |
| PATCH | `/game/{id}` | ✔ | Make a move (send the full board) |
| GET | `/users/{id}` | ✔ | A user's public info |
| GET | `/leaderboard?n=10` | ✔ | Top players by win ratio |

## Background jobs

A Celery worker deletes games that have been waiting for a second player longer than
`ABANDONED_GAME_MAX_AGE_HOURS`; Celery beat enqueues the task every `CLEANUP_INTERVAL_MINUTES`.
Run exactly one beat instance.
