"""Route d'accueil : vérifie que l'API répond."""
from fastapi import APIRouter

router = APIRouter(tags=["accueil"])


@router.get("/")
def tache_racine():
    return {"message": "Je suis fastapi et j'ai reçu ton message !"}
