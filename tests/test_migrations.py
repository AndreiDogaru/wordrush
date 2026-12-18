from alembic import command

from tests.conftest import alembic_config


def test_migrations_can_be_undone_and_redone() -> None:
    """Catches a migration whose downgrade is broken, before anyone needs it."""
    config = alembic_config()

    command.downgrade(config, "base")
    command.upgrade(config, "head")
