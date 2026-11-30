# Tic-Tac-Toe

[![CI](https://github.com/Geger-Metov/tic-tac-toe-v3/actions/workflows/ci.yml/badge.svg)](https://github.com/Geger-Metov/tic-tac-toe-v3/actions/workflows/ci.yml)

A tic-tac-toe REST API with an unbeatable minimax opponent, JWT authentication with
single-use refresh tokens, a leaderboard, and a small React client.

```
.
├── backend/        FastAPI + SQLAlchemy (async) + PostgreSQL + Redis + Celery (see backend/README.md)
├── frontend/       React + Vite + TypeScript, served by nginx (see frontend/README.md)
├── compose.yaml    full stack: db, redis, rabbitmq, app, worker, beat, frontend
├── .env.example    environment variables (copy to .env; one file for the whole repo)
└── .github/        CI (ruff, mypy, pytest, eslint, tsc, build, e2e), dependency audit, Dependabot
```

## Features

- Play against the computer (minimax, never loses) or create an open game for another player to join.
- Auth: signup/login, short-lived access token, **single-use rotating refresh token** (stored in Redis).
- Brute-force protection on login (per-login counter in Redis, `429` + `Retry-After`).
- Move validation on the server: exactly one empty cell changed to the player's own symbol.
- Leaderboard by win ratio, computed in a single SQL query.
- Background cleanup of abandoned games (Celery worker + beat, RabbitMQ broker).
- Alembic migrations, typed code (`mypy --strict`), unit + integration tests, browser e2e tests.

The web client covers login/signup and playing against the computer. Player-vs-player games,
history and the leaderboard are available through the API (see `/docs`) but have no UI yet.

## Quick start

```bash
cp .env.example .env
# set JWT_SECRET_KEY in .env:  openssl rand -hex 32
docker compose up --build
```

The client is at http://localhost:8080 (`FRONTEND_PORT`). nginx serves the static build and
proxies `/api/*` to the `app` service (the `/api` prefix is stripped), so the browser talks to a
single origin and CORS is not needed. The API is also exposed on `APP_PORT`; Swagger UI is at `/docs`.

For live reload during development: `docker compose watch`.

## Development

**Backend** (details in `backend/README.md`):

```bash
docker compose up -d db redis
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn tic_tac_toe.main:app --reload --app-dir src
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy src
```

**Frontend** (the backend must listen on `localhost:8000`):

```bash
cd frontend
pnpm install
pnpm dev          # http://localhost:5173, Vite proxies /api to localhost:8000
pnpm typecheck && pnpm lint && pnpm build
pnpm e2e          # Playwright; needs the full stack (docker compose up)
```

## Design notes

- **Single-use refresh tokens.** Each refresh token's `jti` is stored in Redis with a TTL.
  Redeeming it is one atomic `GETDEL`, so two concurrent requests with the same token cannot
  both succeed; expired, unknown and already-used tokens are indistinguishable.
- **Login rate limiting.** The attempt is counted with an atomic `INCR` _before_ the password
  is checked, so parallel guessing cannot slip past the limit. Unknown logins are counted too,
  and a dummy argon2 hash is verified for them so timing does not reveal whether a login exists.
- **Concurrency on games.** `join` and `move` take a row lock (`SELECT … FOR UPDATE`), so a
  double click or two simultaneous joins cannot overwrite each other. The computer's reply is
  computed inside the same request and transaction.
- **Memoized minimax.** The search is cached by (position, depth, side to move); the whole state
  space is small, so after the first games a computer move takes microseconds instead of ~180 ms
  blocking the event loop.
- **Commit before response.** The DB session dependency commits before the response is sent, so
  a failed commit becomes an error response and a follow-up request always sees the new state.
- **Layers.** `domain` (models, interfaces, exceptions) → `datasource` (repositories, service
  implementations) → `web` (routes, request/response models), wired in `di/container.py`.

## Project history

This is the third iteration of the project; each version was rebuilt on top of the lessons of the previous one.

| Version                                             | What it introduced                                                                                                                                                           |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [v1](https://github.com/Geger-Metov/tic-tac-toe)    | FastAPI basics: minimax opponent, layered architecture with DI, in-memory storage                                                                                            |
| [v2](https://github.com/Geger-Metov/tic-tac-toe-v2) | PostgreSQL + async SQLAlchemy, Alembic, users with Basic Auth, player-vs-player games, Docker, unit and integration tests                                                    |
| **v3** (this repo)                                  | JWT with rotating refresh tokens in Redis, login rate limiting, row-level locking, memoized minimax, Celery background jobs, React client, `mypy --strict`, CI and e2e tests |

## Known limitations

- Tokens are kept in `localStorage` (simple, but exposed to XSS); nginx sets a strict CSP to
  reduce that risk. An `httpOnly` cookie for the refresh token would be the next step.
- `/auth/signup` is not rate limited, and logins are not case-normalized.
- `/game/available` and `/game/history` are not paginated.
- Game rules and minimax live in the service implementation rather than in `domain`.
- The frontend was largely generated with an AI assistant and then reviewed and corrected by hand.

## Checks

- `pre-commit` (`uv tool install pre-commit && pre-commit install`): ruff, mypy, prettier, blocks committing `.env`.
- CI (`.github/workflows/ci.yml`): the same checks plus migrations (`alembic upgrade head`, `alembic check`),
  tests with coverage, a Docker build with a smoke test through nginx, and Playwright e2e tests.
- Dependency audit: a separate weekly workflow, also run when lock files change.
