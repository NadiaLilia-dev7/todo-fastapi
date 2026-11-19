from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import settings

# hide_parameters : les valeurs des requêtes (titres, descriptions…) ne sont jamais recopiées
# dans les messages d'erreur, donc jamais dans les journaux
engine = create_engine(settings.database_url, hide_parameters=True)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db() -> Iterator[Session]:
    """Ouvre une session pour une requête, et la ferme à la fin, même en cas d'erreur."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
