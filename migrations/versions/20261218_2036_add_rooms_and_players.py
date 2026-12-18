"""Add rooms and players"""

import sqlalchemy as sa
from alembic import op

revision = "e7d30db4abba"
down_revision = "1af075d3b3fe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rooms",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=10), nullable=False),
        sa.Column("host_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "players",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("nickname", sa.String(length=20), nullable=False),
        sa.Column("join_number", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "join_number"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(op.f("ix_players_room_id"), "players", ["room_id"], unique=False)
    # Autogenerate put this inside create_table("rooms"), before "players" existed.
    # It can only be added once both tables are there.
    op.create_foreign_key(
        "rooms_host_id_fkey",
        "rooms",
        "players",
        ["host_id"],
        ["id"],
        deferrable=True,
        initially="DEFERRED",
    )


def downgrade() -> None:
    # The tables point at each other, so remove the link before dropping either.
    op.drop_constraint("rooms_host_id_fkey", "rooms", type_="foreignkey")
    op.drop_index(op.f("ix_players_room_id"), table_name="players")
    op.drop_table("players")
    op.drop_table("rooms")
