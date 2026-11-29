# frontend

React 19 + TypeScript + Vite single-page app: sign up, log in, and play
tic-tac-toe against the computer. See the root `README.md` for the big picture.

```bash
pnpm install
pnpm dev          # http://localhost:5173, /api is proxied to localhost:8000 (see vite.config.ts)
pnpm typecheck    # tsc -b
pnpm lint         # eslint
pnpm format       # prettier --write .
pnpm build        # typecheck + production build into dist/
```

- `src/api/` - API client (`client.ts`: tokens in localStorage, single shared refresh on 401) and response types.
- `src/auth/` - auth context; `src/components/` - forms, board, game screen.
- `e2e/` - Playwright tests against a running stack (`E2E_BASE_URL`, default `http://localhost:8080`).
- Production image (`Dockerfile`): built with Node, served by nginx, `/api/*` proxied to `app`.
