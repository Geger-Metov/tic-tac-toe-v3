from pathlib import Path

from dotenv import load_dotenv


def load_env() -> None:
    """
    Load the repository-root .env (shared with docker compose), if there is one.

    Searches upward from this file, so it works regardless of the process's working
    directory and of the layout (backend/src/tic_tac_toe locally, /app/tic_tac_toe in
    Docker). In the Docker image there is no .env (it is in .dockerignore), so this is
    a no-op. Variables already set in the environment win over .env; calling it
    repeatedly is harmless.
    """
    current = Path(__file__).resolve().parent
    for _ in range(8):  # sane limit on how far up to look
        candidate = current / ".env"
        if candidate.is_file():
            load_dotenv(candidate)
            return
        if (current / "compose.yaml").is_file() or (current / ".git").exists():
            return  # reached the repository root without finding a .env: that is fine
        current = current.parent
