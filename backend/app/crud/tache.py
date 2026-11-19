"""Accès à la table tache : une fonction par action.

crud ne connaît pas HTTP : quand une tâche n'existe pas, il renvoie None,
et c'est la route qui répond 404.
"""
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.tache import Tache
from app.schemas.tacheCreation import TacheCreation
from app.schemas.tacheMiseAJour import TacheMiseAJour

logger = logging.getLogger(__name__)


def creer_tache(nouvelle_tache: TacheCreation, db: Session) -> Tache:
    try:
        db_tache = Tache(
            titre=nouvelle_tache.titre,
            description=nouvelle_tache.description,
            etat=nouvelle_tache.etat.value,
            dateEch=nouvelle_tache.dateEch,
            dateCre=nouvelle_tache.dateCre,
            dateMaj=nouvelle_tache.dateMaj,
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
        db_tache.dateEch = tache_modifiee.dateEch
        db_tache.dateMaj = tache_modifiee.dateMaj
        db.commit()
        db.refresh(db_tache)
        return db_tache
    except SQLAlchemyError:
        logger.exception("Échec de la modification de la tâche %s : transaction annulée", tache_id)
        db.rollback()
        raise


def lister_taches(db: Session) -> list[Tache]:
    return db.query(Tache).order_by(Tache.id).all()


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
