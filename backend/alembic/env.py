from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import Connection

from alembic import context

from app.core.config import settings
from app.db.database import Base

# Cet import paraît inutilisé (VS Code le grise), mais il est indispensable : il enregistre
# la table tache dans Base.metadata. Sans lui, « alembic revision --autogenerate » croirait
# que la table a disparu, et générerait une migration qui la SUPPRIME.
from app.models.tache import Tache  # noqa: F401

# L'objet Config d'Alembic : il donne accès aux réglages de alembic.ini
config = context.config

# Les journaux d'Alembic sont réglés dans alembic.ini, mais seulement en ligne de commande.
# Quand les tests transmettent leur connexion, on ne touche pas aux journaux : fileConfig
# retirerait les handlers du logger racine (dont ceux de pytest) et le réglerait sur WARNING,
# ce qui rendrait invisibles les journaux INFO de l'application pendant les tests.
if config.config_file_name is not None and "connection" not in config.attributes:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Les tables que connaît le code : comparées à la base par --autogenerate et par « alembic check »
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Mode hors ligne : écrit le SQL des migrations sans se connecter à la base."""
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Mode normal : applique les migrations sur la base.

    Les tests transmettent leur propre connexion, vers la base de test
    (config.attributes["connection"], recette « Sharing a Connection » de la doc Alembic).
    Sinon, Alembic ouvre sa propre connexion vers la base de settings.
    """
    connexion_transmise = config.attributes.get("connection")
    if connexion_transmise is not None:
        do_run_migrations(connexion_transmise)
        return

    moteur = create_engine(settings.database_url, poolclass=pool.NullPool)
    with moteur.connect() as connexion:
        do_run_migrations(connexion)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
