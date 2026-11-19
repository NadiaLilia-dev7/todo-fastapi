from pydantic import BaseModel, Field
from enum import Enum
from datetime import date

class Etat(str, Enum):
    AFAIRE = "A faire"
    ENCOURS = "En Cours"
    TERMINEE = "Terminée"

class TacheCreation(BaseModel):
    titre: str = Field(min_length=1)
    description: str = Field(min_length=1)
    etat: Etat
    dateEch: date
    dateCre: date = Field(default_factory=date.today)
    dateMaj: date = Field(default_factory=date.today)
