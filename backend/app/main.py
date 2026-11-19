from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.schemas.tacheCreation import TacheCreation
from app.schemas.tacheMiseAJour import TacheMiseAJour
from app import crud
from fastapi import FastAPI, Depends, HTTPException


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app = FastAPI(title="API de gestion des tâches",
             description=
             """
            Cette application permet de :
            - Lister les tâches
            - Récupérer les détails d'une tâche
            - Ajouter une tâche
            - Mettre à jour une tâche
            - Supprimer une tâche
            """)

@app.get("/taches/",status_code=200,
         summary="Récupérer toutes les tâches",
         description="Toutes les tâches de la BDD se retrouvent dans un JSON")
def getAllTache(db : Session = Depends(get_db)):
    return crud.tache.getTaches(db)


@app.get("/taches/{tache_id}", status_code=200)
def getTache(tache_id : int, db : Session = Depends(get_db)):
    une_tache = crud.tache.getTache(tache_id, db)
    if une_tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return une_tache


@app.get("/")
def tache_racine():
    return {"message": "Je suis fastapi et j'ai reçu ton message !"}


@app.post("/taches/", status_code=201)
def createTache(nouvelle_tache : TacheCreation, db : Session = Depends(get_db)):
    return crud.tache.createTache(nouvelle_tache, db)



@app.put("/taches/{tache_id}", status_code=200)
def updateTache(tache_id : int, tache_modifiee : TacheMiseAJour, db : Session = Depends(get_db)):
    tache = crud.tache.updateTache(tache_id, tache_modifiee, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache


@app.delete("/taches/{tache_id}", status_code=200)
def deleteTache(tache_id : int, db : Session = Depends(get_db)):
    tache = crud.tache.deleteTache(tache_id, db)
    if tache is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return tache
