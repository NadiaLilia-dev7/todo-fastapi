"""Routes des tâches : le HTTP (URL, méthodes, codes de réponse). L'accès à la base est dans crud."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.db.database import get_db
from app.schemas.tacheCreation import TacheCreation
from app.schemas.tacheMiseAJour import TacheMiseAJour

# Toutes les routes de ce fichier commencent par /taches, et sont regroupées sous « tâches » dans /docs
router = APIRouter(prefix="/taches", tags=["tâches"])


@router.get("/", status_code=200,
            summary="Récupérer toutes les tâches",
            description="Toutes les tâches de la BDD se retrouvent dans un JSON")
def getAllTache(db : Session = Depends(get_db)):
    return crud.tache.getTaches(db)


@router.get("/{tache_id}", status_code=200)
def getTache(tache_id : int, db : Session = Depends(get_db)):
    une_tache = crud.tache.getTache(tache_id, db)
    if une_tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return une_tache


@router.post("/", status_code=201)
def createTache(nouvelle_tache : TacheCreation, db : Session = Depends(get_db)):
    return crud.tache.createTache(nouvelle_tache, db)


@router.put("/{tache_id}", status_code=200)
def updateTache(tache_id : int, tache_modifiee : TacheMiseAJour, db : Session = Depends(get_db)):
    tache = crud.tache.updateTache(tache_id, tache_modifiee, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache


@router.delete("/{tache_id}", status_code=200)
def deleteTache(tache_id : int, db : Session = Depends(get_db)):
    tache = crud.tache.deleteTache(tache_id, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache
