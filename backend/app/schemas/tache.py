"""Schémas Pydantic des tâches : le JSON qui entre dans l'API, et celui qui en sort."""
from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Etat(str, Enum):
    """Les trois codes d'état, écrits une seule fois. Le front les traduit en libellés (« À faire »…)."""

    A_FAIRE = "a_faire"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"


class TacheCreation(BaseModel):
    """Le JSON accepté pour créer une tâche. Les dates de création et de modification sont écrites par le serveur."""

    # Un champ inconnu (une faute de frappe comme « Description ») est refusé avec un 422,
    # au lieu d'être ignoré : sans ça, la donnée serait perdue sans aucune erreur.
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=1)
    # Facultative : null est accepté, la chaîne vide est refusée (une seule façon de dire « pas de description »)
    description: str | None = Field(default=None, min_length=1)
    etat: Etat
    date_echeance: date


class TacheMiseAJour(BaseModel):
    """Le JSON accepté pour modifier une tâche. La date de modification est écrite par le serveur."""

    # Un champ inconnu (une faute de frappe comme « Description ») est refusé avec un 422,
    # au lieu d'être ignoré : sans ça, la donnée serait perdue sans aucune erreur.
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=1)
    description: str | None = Field(default=None, min_length=1)
    etat: Etat
    date_echeance: date


class TacheLecture(BaseModel):
    """Le JSON renvoyé par l'API pour une tâche : exactement ces champs, rien de plus.

    from_attributes : Pydantic lit les attributs d'un objet SQLAlchemy Tache,
    ce que renvoient les fonctions de crud.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    description: str | None
    etat: Etat
    date_echeance: date
    date_creation: datetime
    date_maj: datetime
