"""Une erreur de base de données est journalisée, annulée, et renvoie une erreur 500."""
import logging

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import database
from app.main import app

TACHE = {"titre": "Courses", "description": "Acheter du pain", "etat": "a_faire", "date_echeance": "2026-11-20"}


def test_une_erreur_de_base_est_journalisee_et_annulee(
    config_alembic: Config, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    rollbacks: list[Session] = []
    rollback_original = Session.rollback

    def commit_en_panne(self: Session) -> None:
        raise SQLAlchemyError("panne simulée")

    def rollback_espion(self: Session) -> None:
        rollbacks.append(self)
        rollback_original(self)

    monkeypatch.setattr(Session, "commit", commit_en_panne)
    monkeypatch.setattr(Session, "rollback", rollback_espion)

    with caplog.at_level(logging.INFO, logger="app"), TestClient(app, raise_server_exceptions=False) as client:
        reponse = client.post("/taches/", json=TACHE)

    assert reponse.status_code == 500
    assert rollbacks, "le rollback n'a pas été appelé"
    erreurs = [r for r in caplog.records if r.name == "app.crud.tache" and r.levelno == logging.ERROR]
    assert len(erreurs) == 1
    assert erreurs[0].exc_info is not None, "la trace de l'erreur doit être jointe au journal"
    assert "Courses" not in caplog.text, "le contenu de la requête ne doit pas être écrit"


def test_les_valeurs_des_requetes_ne_sont_jamais_dans_les_erreurs(config_alembic: Config) -> None:
    """Une erreur SQL ne doit pas recopier les valeurs envoyées (titres, descriptions…) dans son message."""
    with pytest.raises(DBAPIError) as erreur, database.engine.connect() as connexion:
        connexion.execute(text("SELECT CAST(:valeur AS text), 1 / 0"), {"valeur": "contenu-secret"})
    assert "contenu-secret" not in str(erreur.value)
