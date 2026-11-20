"""Accès à la table tache : une fonction par action.

crud ne connaît pas HTTP : quand une tâche n'existe pas, il renvoie None,
et c'est la route qui répond 404.
"""
import logging
from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.tache import Tache
from app.schemas.tache import TacheCreation, TacheMiseAJour

logger = logging.getLogger(__name__)


def creer_tache(nouvelle_tache: TacheCreation, db: Session) -> Tache:
    try:
        maintenant = datetime.now(timezone.utc)
        db_tache = Tache(
            titre=nouvelle_tache.titre,
            description=nouvelle_tache.description,
            etat=nouvelle_tache.etat.value,
            date_echeance=nouvelle_tache.date_echeance,
            date_creation=maintenant,
            date_maj=maintenant,
        )
        db.add(db_tache)
        db.commit()
        db.refresh(db_tache)
        return db_tache
    except SQLAlchemyError:
        logger.exception("Échec de la création d'une tâche : transaction annulée")
        db.rollback()
        raise


def modifier_tache(tache_id: int, tache_modifiee: TacheMiseAJour, db: Session) -> Tache | None:
    try:
        db_tache = db.get(Tache, tache_id)
        if db_tache is None:
            return None
        db_tache.titre = tache_modifiee.titre
        db_tache.description = tache_modifiee.description
        db_tache.etat = tache_modifiee.etat.value
        db_tache.date_echeance = tache_modifiee.date_echeance
        db_tache.date_maj = datetime.now(timezone.utc)
        db.commit()
        db.refresh(db_tache)
        return db_tache
    except SQLAlchemyError:
        logger.exception("Échec de la modification de la tâche %s : transaction annulée", tache_id)
        db.rollback()
        raise


def lister_taches(db: Session) -> Sequence[Tache]:
    return db.scalars(select(Tache).order_by(Tache.id)).all()


def lire_tache(tache_id: int, db: Session) -> Tache | None:
    return db.get(Tache, tache_id)


def supprimer_tache(tache_id: int, db: Session) -> Tache | None:
    try:
        del_tache = db.get(Tache, tache_id)
        if del_tache is None:
            return None
        db.delete(del_tache)
        db.commit()
        return del_tache
    except SQLAlchemyError:
        logger.exception("Échec de la suppression de la tâche %s : transaction annulée", tache_id)
        db.rollback()
        raise
