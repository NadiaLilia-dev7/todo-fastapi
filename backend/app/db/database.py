from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

engine = create_engine(settings.database_url)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    """Ouvre une session pour une requête, et la ferme à la fin, même en cas d'erreur."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
