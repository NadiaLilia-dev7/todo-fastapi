from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.models.tache import Tache
from app.schemas.tacheCreation import TacheCreation
from app.schemas.tacheMiseAJour import TacheMiseAJour

def createTache(nouvelle_tache: TacheCreation, db: Session):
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
        db.rollback()
        raise


def updateTache(tache_id : int, tache_modifiee : TacheMiseAJour, db: Session):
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
        db.rollback()
        raise
        

def getTaches(db: Session):
    taches = db.query(Tache).order_by(Tache.id).all()
    return taches

def getTache(tache_id: int, db: Session):
    une_tache= db.get(Tache, tache_id)
    return une_tache

def deleteTache(tache_id: int, db: Session):
    try:
        del_tache = db.get(Tache, tache_id)
        if del_tache is None:
            return None
        db.delete(del_tache)
        db.commit()
        return del_tache
    except SQLAlchemyError:
        db.rollback()
        raise

