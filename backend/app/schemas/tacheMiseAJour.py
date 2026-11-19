from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class Etat(str, Enum):
    A_FAIRE = "a_faire"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"


class TacheMiseAJour(BaseModel):
    """Le JSON accepté pour modifier une tâche. La date de modification est écrite par le serveur."""

    titre: str = Field(min_length=1)
    description: str | None = Field(default=None, min_length=1)
    etat: Etat
    date_echeance: date
