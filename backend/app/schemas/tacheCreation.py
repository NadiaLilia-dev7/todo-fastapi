from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class Etat(str, Enum):
    A_FAIRE = "a_faire"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"


class TacheCreation(BaseModel):
    """Le JSON accepté pour créer une tâche. Les dates de création et de modification sont écrites par le serveur."""

    titre: str = Field(min_length=1)
    # Facultative : null est accepté, la chaîne vide est refusée (une seule façon de dire « pas de description »)
    description: str | None = Field(default=None, min_length=1)
    etat: Etat
    date_echeance: date
