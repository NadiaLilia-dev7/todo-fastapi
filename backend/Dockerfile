# Image de départ : Python 3.12 officiel, version exacte, Debian allégée
FROM python:3.12.16-slim-trixie

# Réglages de Python et de pip dans le conteneur
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Dossier de travail dans l'image
WORKDIR /app

# Utilisateur sans droits d'administration
RUN useradd --uid 1000 --no-create-home --shell /usr/sbin/nologin api

# Les bibliothèques d'abord : cette couche est réutilisée tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install -r requirements.txt

# Puis le code
COPY . .

# À partir d'ici, tout tourne avec l'utilisateur api
USER api

# Le port sur lequel l'API écoute
EXPOSE 8000

# Au démarrage : les migrations, puis l'API
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
