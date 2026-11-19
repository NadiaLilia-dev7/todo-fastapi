"""Préparation des tests : une base dédiée, jamais la base de l'application."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, DATABASE_URL
from app.main import app, get_db

# La base de test : même serveur, même utilisateur, avec « _test » au bout du nom
URL_APPLICATION = make_url(DATABASE_URL)
URL_TEST = URL_APPLICATION.set(database=f"{URL_APPLICATION.database}_test")

# Garde-fou : les tests refusent de tourner sur une base qui n'est pas une base de test
if not URL_TEST.database.endswith("_test"):
    raise RuntimeError(f"Base de test refusée : {URL_TEST.database}")


def creer_base_de_test_si_absente():
    """Crée la base de test au premier lancement des tests."""
    moteur = create_engine(URL_APPLICATION.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with moteur.connect() as connexion:
        existe = connexion.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :nom"), {"nom": URL_TEST.database}
        )
        if not existe:
            connexion.execute(text(f'CREATE DATABASE "{URL_TEST.database}"'))
    moteur.dispose()


@pytest.fixture(scope="session")
def moteur_test():
    """Une seule fois pour tous les tests : la base de test et sa table."""
    creer_base_de_test_si_absente()
    moteur = create_engine(URL_TEST)
    Base.metadata.create_all(moteur)
    yield moteur
    Base.metadata.drop_all(moteur)
    moteur.dispose()


@pytest.fixture
def client(moteur_test):
    """Pour chaque test : une table vide et une API branchée sur la base de test."""
    with moteur_test.begin() as connexion:
        connexion.execute(text("TRUNCATE tache RESTART IDENTITY"))

    SessionTest = sessionmaker(bind=moteur_test, autocommit=False, autoflush=False)

    def get_db_test():
        db = SessionTest()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_test
    with TestClient(app) as client_test:
        yield client_test
    app.dependency_overrides.clear()
