from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from db.database import SessionLocal
from schemas.tacheCreation import TacheCreation
from schemas.tacheMiseAJour import TacheMiseAJour
import crud.tache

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

@app.get("/taches/",
         summary="Récupérer toutes les tâches",
         description="Toutes les tâches de la BDD se retrouvent dans un JSON")
def getAllTache(db : Session = Depends(get_db)):
    return {"message": "Fonction qui va récupérer toutes les tâches !"}


@app.get("/taches/{tache_id}")
def getTache(tache_id : int, db : Session = Depends(get_db)):
    return {"message": f"Les tâches à effectuer ..{tache_id}.."}


@app.get("/")
def tache_racine():
    return {"message": "Je suis fastapi et j'ai reçu ton message !"}


@app.post("/taches/", status_code=201)
def createTache(nouvelle_tache : TacheCreation, db : Session = Depends(get_db)):
    return crud.tache.createTache(nouvelle_tache, db)



@app.put("/taches/{tache_id}")
def updateTache(tache_id : int, tache_modifiee : TacheMiseAJour, db : Session = Depends(get_db)):
    return {"message": f"Je vais modifier la tâche {tache_id}", "nouvelleValeur": tache_modifiee}



@app.delete("/taches/{tache_id}")
def deleteTache(tache_id : int, db : Session = Depends(get_db)):
    return {"message": f"Je vais supprimer la tâche {tache_id}"}
