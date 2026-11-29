// Types mirror the backend responses (web/model/response_model.py).

export type GameStatus = "WAITING_FOR_PLAYER" | "PLAYER_TURN" | "DRAW" | "WIN";

/** Cell: 0 is empty, 1 is X, -1 is O. */
export type Cell = -1 | 0 | 1;
export type Grid = Cell[][];

export interface Game {
  id: string;
  board: { grid: Grid };
  player_x_id: string;
  player_o_id: string | null;
  vs_computer: boolean;
  state: {
    status: GameStatus;
    /** Whose turn it is (PLAYER_TURN) or the winner (WIN). */
    player_id?: string | null;
  };
  created_at: string;
}

export interface Tokens {
  accessToken: string;
  refreshToken: string;
}

export interface User {
  id: string;
  login: string;
}
