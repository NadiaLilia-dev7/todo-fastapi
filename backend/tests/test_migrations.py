"""Les migrations Alembic : concordance avec le modèle, et conversion des données existantes."""
from collections.abc import Callable
from datetime import date, datetime, timezone
from typing import Any

import pytest
from alembic import command
from sqlalchemy import text

from app.db import database

REVISION_INITIALE = "658d76614555"


def executer(sql: str) -> list[Any]:
    """Exécute du SQL sur la base de test et renvoie les lignes éventuelles."""
    with database.engine.begin() as connexion:
        resultat = connexion.execute(text(sql))
        return resultat.fetchall() if resultat.returns_rows else []


def test_le_modele_correspond_aux_migrations(alembic: Callable[..., None]) -> None:
    """Échoue si le modèle a changé sans migration, ou si une migration ne correspond pas au modèle."""
    alembic(command.check)


def test_la_migration_du_contrat_convertit_les_donnees(alembic: Callable[..., None]) -> None:
    """Une tâche enregistrée avant la migration est convertie, puis retrouve ses valeurs au downgrade.

    La migration tourne sur une connexion réglée sur Auckland (UTC+13) : la conversion des dates
    ne doit pas dépendre du fuseau réglé sur le serveur.
    """
    executer("TRUNCATE tache RESTART IDENTITY")
    alembic(command.downgrade, REVISION_INITIALE)
    try:
        executer(
            'INSERT INTO tache (titre, description, etat, "dateEch", "dateCre", "dateMaj") '
            "VALUES ('Courses', 'Pain', 'En Cours', '2026-11-20', '2026-11-16', '2026-11-17')"
        )

        alembic(command.upgrade, "head", fuseau="Pacific/Auckland")
        [ligne] = executer("SELECT titre, description, etat, date_echeance, date_creation, date_maj FROM tache")
        assert (ligne.titre, ligne.description) == ("Courses", "Pain")
        assert ligne.etat == "en_cours"
        assert ligne.date_echeance == date(2026, 11, 20)
        assert ligne.date_creation == datetime(2026, 11, 16, tzinfo=timezone.utc)  # minuit UTC du jour enregistré
        assert ligne.date_maj == datetime(2026, 11, 17, tzinfo=timezone.utc)

        alembic(command.downgrade, REVISION_INITIALE, fuseau="Pacific/Auckland")
        [ligne] = executer('SELECT titre, description, etat, "dateEch", "dateCre", "dateMaj" FROM tache')
        assert (ligne.titre, ligne.description, ligne.etat) == ("Courses", "Pain", "En Cours")
        assert (ligne.dateEch, ligne.dateCre, ligne.dateMaj) == (date(2026, 11, 20), date(2026, 11, 16), date(2026, 11, 17))
    finally:
        executer("TRUNCATE tache RESTART IDENTITY")
        alembic(command.upgrade, "head")


def test_la_migration_refuse_des_donnees_incompletes(alembic: Callable[..., None]) -> None:
    """Une tâche sans titre empêche la migration, et rien n'est modifié."""
    executer("TRUNCATE tache RESTART IDENTITY")
    alembic(command.downgrade, REVISION_INITIALE)
    try:
        executer("INSERT INTO tache (titre, etat) VALUES (NULL, 'A faire')")
        with pytest.raises(RuntimeError, match="Migration arrêtée"):
            alembic(command.upgrade, "head")
        [ligne] = executer("SELECT version_num FROM alembic_version")
        assert ligne.version_num == REVISION_INITIALE
    finally:
        executer("TRUNCATE tache RESTART IDENTITY")
        alembic(command.upgrade, "head")


def test_un_seul_index_sur_la_cle_primaire(alembic: Callable[..., None]) -> None:
    """La clé primaire a déjà son index : ix_tache_id faisait doublon et a été retiré."""
    index = {ligne.indexname for ligne in executer("SELECT indexname FROM pg_indexes WHERE tablename = 'tache'")}
    assert index == {"tache_pkey"}
