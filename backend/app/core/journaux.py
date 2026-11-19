"""Journaux de l'application : configurés une seule fois, au démarrage."""
import logging

# Chaque ligne porte la date, le niveau et le module d'où vient le message
FORMAT = "%(asctime)s %(levelname)s %(name)s : %(message)s"


def configurer_journaux() -> None:
    """Règle les journaux pour toute l'application.

    Les modules de l'application (app.*) écrivent à partir du niveau INFO. Les bibliothèques
    restent à WARNING : SQLAlchemy n'écrit donc jamais les requêtes SQL ni leurs valeurs.
    Si les journaux sont déjà configurés (par pytest, par exemple), rien n'est remplacé.
    """
    logging.basicConfig(level=logging.WARNING, format=FORMAT)
    logging.getLogger("app").setLevel(logging.INFO)
