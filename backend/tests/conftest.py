"""Préparation des tests : une base dédiée, construite par les migrations Alembic.

Les tests ne touchent jamais la base de l'application : le moteur de l'application
est lui-même dirigé vers la base de test, et un garde-fou vérifie la base réellement
utilisée avant toute suppression ou écriture.
"""
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, pool, text

from app.core.config import settings

# AVANT d'importer l'application : la configuration vise la base de test.
# Le moteur de app.db.database est créé à son import, avec cette adresse.
BASE_APPLICATION = settings.postgres_db
settings.postgres_db = f"{BASE_APPLICATION}_test"

from app.db import database  # noqa: E402  (importé après le changement de base, volontairement)
from app.main import app  # noqa: E402

FICHIER_ALEMBIC = Path(__file__).resolve().parents[1] / "alembic.ini"


def verifier_base_de_test(nom: str) -> None:
    """Garde-fou : arrête tout si la base n'est pas une base de test."""
    if not nom.endswith("_test") or nom == BASE_APPLICATION:
        raise RuntimeError(f"Tests arrêtés : la base « {nom} » n'est pas une base de test.")


# Le moteur réellement créé par l'application doit viser la base de test
BASE_TEST = database.engine.url.database
verifier_base_de_test(BASE_TEST)


def recreer_base_de_test() -> None:
    """Supprime puis recrée la base de test : jamais d'état hérité d'un lancement interrompu."""
    verifier_base_de_test(BASE_TEST)
    moteur = create_engine(database.engine.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with moteur.connect() as connexion:
        connexion.execute(text(f'DROP DATABASE IF EXISTS "{BASE_TEST}" WITH (FORCE)'))
        connexion.execute(text(f'CREATE DATABASE "{BASE_TEST}"'))
    moteur.dispose()


def lancer_alembic(
    config: Config, commande: Callable[..., None], *arguments: str, fuseau: str | None = None
) -> None:
    """Lance une commande Alembic sur la base de test, après le garde-fou.

    fuseau : règle la connexion sur un autre fuseau horaire que UTC, pour vérifier
    qu'une migration ne dépend pas du réglage du serveur.
    """
    moteur = database.engine
    if fuseau is not None:
        moteur = create_engine(
            database.engine.url, poolclass=pool.NullPool, connect_args={"options": f"-c timezone={fuseau}"}
        )
    with moteur.begin() as connexion:
        verifier_base_de_test(connexion.scalar(text("SELECT current_database()")))
        config.attributes["connection"] = connexion
        commande(config, *arguments)


@pytest.fixture(scope="session")
def config_alembic() -> Iterator[Config]:
    """Une fois pour tous les tests : la base de test, construite par les migrations."""
    recreer_base_de_test()
    config = Config(str(FICHIER_ALEMBIC))
    lancer_alembic(config, command.upgrade, "head")
    yield config
    lancer_alembic(config, command.downgrade, "base")


@pytest.fixture
def alembic(config_alembic: Config) -> Callable[..., None]:
    """Lance une commande Alembic sur la base de test, garde-fou compris."""
    return lambda commande, *arguments, **options: lancer_alembic(config_alembic, commande, *arguments, **options)


@pytest.fixture
def client(config_alembic: Config) -> Iterator[TestClient]:
    """Pour chaque test : une table vide et l'API, dont le moteur vise la base de test."""
    with database.engine.begin() as connexion:
        connexion.execute(text("TRUNCATE tache RESTART IDENTITY"))
    with TestClient(app) as client_test:
        yield client_test
