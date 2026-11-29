import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "../api/client";
import type { Game, Grid, User } from "../api/types";
import { Board } from "./Board";

// Id of the current game, per user: the backend has no "my active games" yet.
const gameKey = (userId: string) => `ttt.game.${userId}`;

function storedGameId(userId: string): string | null {
  try {
    return localStorage.getItem(gameKey(userId));
  } catch {
    return null;
  }
}

function storeGameId(userId: string, id: string | null): void {
  try {
    if (id === null) localStorage.removeItem(gameKey(userId));
    else localStorage.setItem(gameKey(userId), id);
  } catch {
    /* ignore */
  }
}

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 0) return error.message;
    if (error.status === 409)
      return "Move rejected: the game has changed. Board refreshed.";
    if (error.status === 400) return "Move rejected. Board refreshed.";
  }
  return "Something went wrong. Please try again.";
}

function statusText(game: Game | null, user: User, moving: boolean): string {
  if (game === null) return "Start a game";
  const { status, player_id } = game.state;
  if (status === "WIN")
    return player_id === user.id ? "You won!" : "The computer won";
  if (status === "DRAW") return "Draw";
  if (moving) return "Computer is thinking…";
  return player_id === user.id ? "Your turn" : "Computer's turn";
}

export function GamePage({
  user,
  onLogout,
}: {
  user: User;
  onLogout: () => void;
}) {
  const [game, setGame] = useState<Game | null>(null);
  // Load a game only if its id was saved last time.
  const [loading, setLoading] = useState(() => storedGameId(user.id) !== null);
  // busy disables the controls; moving is true only during the move request.
  const [busy, setBusy] = useState(false);
  const [moving, setMoving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Resume a game started before the page was reloaded.
  useEffect(() => {
    let cancelled = false;
    const id = storedGameId(user.id);
    if (id === null) return;
    api
      .getGame(id)
      .then((g) => {
        if (!cancelled && g.vs_computer && g.player_x_id === user.id)
          setGame(g);
        else if (!cancelled) storeGameId(user.id, null);
      })
      .catch((e) => {
        // The game is gone or not ours: forget it. Other errors keep the id.
        if (e instanceof ApiError && (e.status === 404 || e.status === 403))
          storeGameId(user.id, null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [user.id]);

  const startGame = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const created = await api.createGameVsComputer();
      storeGameId(user.id, created.id);
      setGame(created);
    } catch (e) {
      setError(describeError(e));
    } finally {
      setBusy(false);
    }
  }, [user.id]);

  const myTurn =
    game !== null &&
    game.state.status === "PLAYER_TURN" &&
    game.state.player_id === user.id;

  const onCellClick = async (row: number, col: number) => {
    if (game === null || busy || !myTurn || game.board.grid[row][col] !== 0)
      return;

    const previous = game;
    // The player created the game, so they are X (1). Draw the move right away.
    const grid: Grid = game.board.grid.map((r) => [...r]);
    grid[row][col] = 1;
    setGame({ ...game, board: { grid } });
    setBusy(true);
    setMoving(true);
    setError(null);

    try {
      // The response already contains the computer's reply.
      setGame(await api.makeMove(game.id, grid));
    } catch (e) {
      setGame(previous);
      setError(describeError(e));
      if (e instanceof ApiError && (e.status === 400 || e.status === 409)) {
        try {
          setGame(await api.getGame(previous.id));
        } catch {
          /* keep the rollback to the previous state */
        }
      }
    } finally {
      setBusy(false);
      setMoving(false);
    }
  };

  const finished =
    game !== null &&
    (game.state.status === "WIN" || game.state.status === "DRAW");
  const emptyGrid: Grid = [
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
  ];

  return (
    <div className="page">
      <header className="topbar">
        <span className="who">{user.login}</span>
        <button type="button" className="link" onClick={onLogout}>
          Log out
        </button>
      </header>

      <main className="game">
        <h1
          className={`status${finished ? " status-final" : ""}`}
          aria-live="polite"
        >
          {loading ? "Loading…" : statusText(game, user, moving)}
        </h1>

        <Board
          grid={game?.board.grid ?? emptyGrid}
          interactive={myTurn && !busy}
          onCellClick={onCellClick}
        />

        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}

        {!loading && (
          <button
            type="button"
            className="primary"
            onClick={startGame}
            disabled={busy}
          >
            {game === null ? "Play against the computer" : "New game"}
          </button>
        )}
        {!loading && game === null && (
          <p className="hint">You play X and move first.</p>
        )}
      </main>
    </div>
  );
}
