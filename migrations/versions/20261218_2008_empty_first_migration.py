"""Empty first migration"""

import sqlalchemy as sa  # noqa: F401  # pyright: ignore[reportUnusedImport]

revision = "1af075d3b3fe"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
