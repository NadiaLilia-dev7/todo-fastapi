"""Point d'entrée de l'API : crée l'application et branche les routeurs."""
from fastapi import FastAPI

from app.api import accueil, taches
from app.core.journaux import configurer_journaux

configurer_journaux()

# Sans indentation : en Markdown, une ligne qui commence par 4 espaces ou plus est affichée comme du code
DESCRIPTION = """\
Cette application permet de :

- Lister les tâches
- Récupérer les détails d'une tâche
- Ajouter une tâche
- Mettre à jour une tâche
- Supprimer une tâche
"""

app = FastAPI(title="API de gestion des tâches", description=DESCRIPTION)

app.include_router(accueil.router)
app.include_router(taches.router)
