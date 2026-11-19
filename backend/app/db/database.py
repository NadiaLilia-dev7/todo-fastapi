from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# hide_parameters : les valeurs des requêtes (titres, descriptions…) ne sont jamais recopiées
#   dans les messages d'erreur, donc jamais dans les journaux.
# timezone=utc : chaque connexion parle en UTC, quel que soit le réglage du serveur PostgreSQL ;
#   les horodatages arrivent donc toujours avec le décalage +00:00.
engine = create_engine(
    settings.database_url,
    hide_parameters=True,
    connect_args={"options": "-c timezone=utc"},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

class Base(DeclarativeBase):
    """Classe mère des modèles : toute classe qui en hérite devient une table."""


def get_db() -> Iterator[Session]:
    """Ouvre une session pour une requête, et la ferme à la fin, même en cas d'erreur."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
