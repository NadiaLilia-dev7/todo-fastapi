"""La table tache, décrite en SQLAlchemy 2 : chaque colonne a son type Python.

Avec Mapped, l'acceptation de NULL découle du type : Mapped[str] donne une colonne
NOT NULL, Mapped[str | None] une colonne qui accepte NULL (seule la description).
"""
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Tache(Base):
    __tablename__ = "tache"
    # La base refuse tout état qui n'est pas un des trois codes
    __table_args__ = (
        CheckConstraint("etat IN ('a_faire', 'en_cours', 'terminee')", name="ck_tache_etat"),
    )

    # Pas d'index=True : la clé primaire a déjà son propre index (tache_pkey)
    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(String)
    etat: Mapped[str] = mapped_column(String)
    # Un jour du calendrier de l'utilisateur, sans heure ni fuseau
    date_echeance: Mapped[date] = mapped_column(Date)
    # Des instants, enregistrés en UTC. DateTime(timezone=True) est explicite :
    # Mapped[datetime] seul donnerait un timestamp WITHOUT time zone, sans prévenir.
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    date_maj: Mapped[datetime] = mapped_column(DateTime(timezone=True))
