from pydantic import BaseModel, Field
from enum import Enum
from datetime import date

class Etat(str, Enum):
    AFAIRE = "A faire"
    ENCOURS = "En Cours"
    TERMINEE = "Terminée"

class Tache(BaseModel):
    titre: str = Field(min_length=1)
    description : str = Field(min_length=1)
    etat :  Etat
    dataEch : date
    dataMaj : date = date.today()