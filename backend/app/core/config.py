"""Configuration de l'API : lue une seule fois, vérifiée au démarrage."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# Le .env est à la racine du projet (todo_fastapi/.env). Son chemin est calculé
# à partir de ce fichier, pas du dossier courant : il est trouvé d'où qu'on lance l'API.
FICHIER_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Chaque variable est déclarée avec son type. S'il en manque une, l'API refuse de démarrer."""

    model_config = SettingsConfigDict(env_file=FICHIER_ENV, extra="ignore", hide_input_in_errors=True)

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int

    @property
    def database_url(self) -> URL:
        """Adresse de la base, construite une seule fois et réutilisée par Alembic et les tests."""
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
