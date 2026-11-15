from fastapi import FastAPI, Depends
from todo_fastapi.backend.schemas.tacheCreation import TacheCreation
from sqlalchemy.orm import Session
from db.database import SessionLocal
from crud.tache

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


@app.post("/taches/")
def createTache(t : TacheCreation, db : Session = Depends(get_db)):
    return {"message": "Tâche reçue", "tache": t}


@app.put("/taches/{tache_id}")
def updateTache(tache_id : int, t : Tache, db : Session = Depends(get_db)):
    return {"message": f"Je vais modifier la tâche {tache_id}", "nouvelleValeur": t}


@app.delete("/taches/{tache_id}")
def deleteTache(tache_id : int, db : Session = Depends(get_db)):
    return {"message": f"Je vais supprimer la tâche {tache_id}"}
