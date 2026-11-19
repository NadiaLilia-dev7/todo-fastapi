"""Les migrations Alembic et le modèle SQLAlchemy décrivent-ils la même base ?"""
from collections.abc import Callable

from alembic import command


def test_le_modele_correspond_aux_migrations(alembic: Callable[..., None]) -> None:
    """Échoue si le modèle a changé sans migration, ou si une migration ne correspond pas au modèle."""
    alembic(command.check)
