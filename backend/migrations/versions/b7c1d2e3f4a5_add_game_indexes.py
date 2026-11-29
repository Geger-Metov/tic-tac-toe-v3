"""add game indexes

Revision ID: b7c1d2e3f4a5
Revises: 165aff67687c
Create Date: 2026-11-27 12:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7c1d2e3f4a5"
down_revision: str | Sequence[str] | None = "165aff67687c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(op.f("ix_games_status"), "games", ["status"], unique=False)
    op.create_index(op.f("ix_games_player_x_id"), "games", ["player_x_id"], unique=False)
    op.create_index(op.f("ix_games_player_o_id"), "games", ["player_o_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_games_player_o_id"), table_name="games")
    op.drop_index(op.f("ix_games_player_x_id"), table_name="games")
    op.drop_index(op.f("ix_games_status"), table_name="games")
