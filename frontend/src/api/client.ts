import type { Game, Grid, Tokens, User } from "./types";

const BASE = "/api";
const ACCESS_KEY = "ttt.access";
const REFRESH_KEY = "ttt.refresh";

export class ApiError extends Error {
  readonly status: number;
  /** Seconds until the next attempt (Retry-After header on 429). */
  readonly retryAfter?: number;

  constructor(status: number, message: string, retryAfter?: number) {
    super(message);
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

// ---- token storage ----------------------------------------------------------
// localStorage may be unavailable (private mode, blocked site data); then we
// simply work without persistence across reloads.

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    /* storage unavailable */
  }
}

export const tokenStore = {
  access: () => read(ACCESS_KEY),
  refresh: () => read(REFRESH_KEY),
  has: () => read(ACCESS_KEY) !== null && read(REFRESH_KEY) !== null,
  save(tokens: Tokens) {
    write(ACCESS_KEY, tokens.accessToken);
    write(REFRESH_KEY, tokens.refreshToken);
  },
  clear() {
    write(ACCESS_KEY, null);
    write(REFRESH_KEY, null);
  },
  accessKey: ACCESS_KEY,
};

let authLostHandler: (() => void) | null = null;
/** Called when the session could not be refreshed: show the login form. */
export function setAuthLostHandler(handler: (() => void) | null): void {
  authLostHandler = handler;
}

// ---- token refresh ----------------------------------------------------------
// The refresh token is single-use: the backend issues a new pair and revokes
// the old one, so concurrent refreshes would make the second one fail with 401
// and log the user out.
//  - within a tab, all callers share one request (inflight);
//  - across tabs, refreshes are queued via Web Locks, and a latecomer sees the
//    new access token and skips refreshing.

let inflight: Promise<boolean> | null = null;

async function doRefresh(staleAccess: string | null): Promise<boolean> {
  const current = tokenStore.access();
  // Already refreshed by someone else.
  if (current !== null && current !== staleAccess) return true;

  const refreshToken = tokenStore.refresh();
  if (refreshToken === null) return false;

  // A network error is deliberately not caught here: it propagates as "cannot
  // reach the server" and the session is kept (the server rejected nothing).
  const res = await fetch(`${BASE}/auth/token/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refreshToken }),
  });
  // Only a definitive rejection means the session is lost; 5xx, 429 etc. are
  // transient and must not log the user out.
  if (res.status === 400 || res.status === 401 || res.status === 403)
    return false;
  if (!res.ok) throw await toApiError(res);
  tokenStore.save((await res.json()) as Tokens);
  return true;
}

function refreshTokens(staleAccess: string | null): Promise<boolean> {
  if (inflight === null) {
    const run = () => doRefresh(staleAccess);
    const task =
      "locks" in navigator
        ? navigator.locks.request("ttt-token-refresh", run)
        : run();
    inflight = task.finally(() => {
      inflight = null;
    });
  }
  return inflight;
}

// ---- requests ---------------------------------------------------------------

async function toApiError(res: Response): Promise<ApiError> {
  let message = `Error ${res.status}`;
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") message = body.detail;
  } catch {
    /* body is not JSON: keep the generic message */
  }
  const retry = Number(res.headers.get("Retry-After"));
  return new ApiError(
    res.status,
    message,
    Number.isFinite(retry) && retry > 0 ? retry : undefined,
  );
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH";
  body?: unknown;
  /** false: send the request without a token (login, signup). */
  auth?: boolean;
}

async function request<T>(
  path: string,
  { method = "GET", body, auth = true }: RequestOptions = {},
): Promise<T> {
  const send = (token: string | null) =>
    fetch(`${BASE}${path}`, {
      method,
      headers: {
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(token !== null ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

  let res: Response;
  const usedToken = auth ? tokenStore.access() : null;
  try {
    res = await send(usedToken);
    if (auth && res.status === 401) {
      if (await refreshTokens(usedToken)) {
        res = await send(tokenStore.access());
      }
      if (res.status === 401) {
        tokenStore.clear();
        authLostHandler?.();
      }
    }
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError(
      0,
      "Cannot reach the server. Check your connection and try again.",
    );
  }

  if (!res.ok) throw await toApiError(res);
  return (await res.json()) as T;
}

// ---- API methods ------------------------------------------------------------

export const api = {
  async signup(login: string, password: string): Promise<void> {
    await request("/auth/signup", {
      method: "POST",
      body: { login, password },
      auth: false,
    });
  },

  async login(login: string, password: string): Promise<void> {
    const tokens = await request<Tokens>("/auth/login", {
      method: "POST",
      body: { login, password },
      auth: false,
    });
    tokenStore.save(tokens);
  },

  me: () => request<User>("/auth/me"),

  createGameVsComputer: () =>
    request<Game>("/game", { method: "POST", body: { vs_computer: true } }),

  getGame: (id: string) => request<Game>(`/game/${id}`),

  /** The backend takes the whole board and finds the single changed cell.
   *  The response already contains the computer's reply move. */
  makeMove: (id: string, grid: Grid) =>
    request<Game>(`/game/${id}`, {
      method: "PATCH",
      body: { board: { grid } },
    }),
};
