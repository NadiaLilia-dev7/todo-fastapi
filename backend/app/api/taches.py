"""Routes des tâches : le HTTP (URL, méthodes, codes de réponse). L'accès à la base est dans crud.

response_model décrit exactement le JSON renvoyé (TacheLecture) : FastAPI filtre la réponse
sur ces champs et les affiche dans /docs. Les fonctions renvoient des objets SQLAlchemy Tache,
que Pydantic lit grâce à from_attributes.
"""
from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.db.database import get_db
from app.models.tache import Tache
from app.schemas.tache import TacheCreation, TacheLecture, TacheMiseAJour

# Toutes les routes de ce fichier commencent par /taches, et sont regroupées sous « tâches » dans /docs
router = APIRouter(prefix="/taches", tags=["tâches"])

# Le 404 documenté dans /docs, pour les routes qui visent une tâche précise
TACHE_INTROUVABLE = {404: {"description": "Tâche introuvable"}}


@router.get("/", status_code=200, response_model=list[TacheLecture],
            summary="Récupérer toutes les tâches",
            description="Toutes les tâches de la BDD se retrouvent dans un JSON")
def lister_taches(db: Session = Depends(get_db)) -> Sequence[Tache]:
    return crud.tache.lister_taches(db)


@router.get("/{tache_id}", status_code=200, response_model=TacheLecture, responses=TACHE_INTROUVABLE)
def lire_tache(tache_id: int, db: Session = Depends(get_db)) -> Tache:
    une_tache = crud.tache.lire_tache(tache_id, db)
    if une_tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return une_tache


@router.post("/", status_code=201, response_model=TacheLecture)
def creer_tache(nouvelle_tache: TacheCreation, db: Session = Depends(get_db)) -> Tache:
    return crud.tache.creer_tache(nouvelle_tache, db)


@router.put("/{tache_id}", status_code=200, response_model=TacheLecture, responses=TACHE_INTROUVABLE)
def modifier_tache(tache_id: int, tache_modifiee: TacheMiseAJour, db: Session = Depends(get_db)) -> Tache:
    tache = crud.tache.modifier_tache(tache_id, tache_modifiee, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache


@router.delete("/{tache_id}", status_code=200, response_model=TacheLecture, responses=TACHE_INTROUVABLE)
def supprimer_tache(tache_id: int, db: Session = Depends(get_db)) -> Tache:
    tache = crud.tache.supprimer_tache(tache_id, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache
