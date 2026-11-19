"""Route d'accueil : vérifie que l'API répond."""
from fastapi import APIRouter

router = APIRouter(tags=["accueil"])


@router.get("/", response_model=dict[str, str])
def accueil() -> dict[str, str]:
    return {"message": "Je suis fastapi et j'ai reçu ton message !"}
