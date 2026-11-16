from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.tache import Tache
from schemas.tacheCreation import TacheCreation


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


def updateTache(id: int, db: Session):
    pass

def getTaches(db: Session):
    pass

def getTache(id: int, db: Session):
    pass

def deleteTache(id: int, db: Session):
    pass
