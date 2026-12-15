# todo-fastapi

API REST qui permet de créer, lire, modifier et supprimer des tâches enregistrées dans PostgreSQL. C'est le backend de Hype Motiv, le nom de l'application complète, dont le front React est en cours de développement dans `frontend/`.

## État d'avancement

- **Fait** : l'API (cinq actions sur les tâches, validation, documentation interactive), la base PostgreSQL et ses migrations Alembic, le lancement par Docker Compose, 27 tests automatisés.
- **En cours** : le front React. Le projet est configuré (Vite, TypeScript strict, ESLint, Tailwind CSS, couleurs des thèmes jour et nuit), mais il n'affiche encore qu'un titre et n'appelle pas l'API : il n'est pas encore utile de le lancer.
- **Prévu** : les écrans du front, puis côté API le CORS, des filtres, la modification partielle (`PATCH`) et les tâches urgentes. Le détail est dans la [feuille de route](docs/ARCHITECTURE.md#12-feuille-de-route).

## Technologies

| Rôle | Outils |
| --- | --- |
| API | Python 3.12, FastAPI, uvicorn |
| Validation et configuration | Pydantic 2, pydantic-settings |
| Base de données | PostgreSQL 17 |
| Accès à la base | SQLAlchemy 2 (pilote psycopg2) |
| Migrations | Alembic |
| Conteneurs | Docker, Docker Compose |
| Tests | pytest |
| Front (en cours) | React 19, TypeScript, Vite, Tailwind CSS 4, React Router (installé, pas encore utilisé) |

Les versions exactes sont figées dans `backend/requirements.txt` et `frontend/package.json`.

## Routes de l'API

| Méthode | Adresse | Rôle | Réponse |
| --- | --- | --- | --- |
| GET | `/` | Vérifie que l'API répond | 200 |
| GET | `/taches/` | Liste toutes les tâches, triées par `id` | 200 |
| GET | `/taches/{tache_id}` | Lit une tâche | 200, ou 404 si elle n'existe pas |
| POST | `/taches/` | Crée une tâche | 201 |
| PUT | `/taches/{tache_id}` | Remplace les données d'une tâche | 200, ou 404 |
| DELETE | `/taches/{tache_id}` | Supprime une tâche et la renvoie | 200, ou 404 |

Des données refusées (champ manquant ou inconnu, titre vide, état inconnu, identifiant qui n'est pas un nombre entier) reçoivent une réponse 422.

Corps attendu par `POST` et `PUT` :

```json
{
  "titre": "Courses",
  "description": "Acheter du pain",
  "etat": "a_faire",
  "date_echeance": "2026-11-20"
}
```

- `etat` : `a_faire`, `en_cours` ou `terminee`.
- `description` : facultative (`null` est accepté, un texte vide est refusé).
- L'API ajoute elle-même `id`, `date_creation` et `date_maj` (en UTC) ; le client ne peut pas les envoyer.

## Installation

Prérequis :

- Git ;
- Docker, avec Docker Compose (commande `docker compose`) ;
- Python 3.12 avec son module venv, pour les tests (sous Ubuntu : paquet `python3.12-venv`) ;
- les ports 8000 et 5433 libres sur la machine (5433 se change avec `POSTGRES_PORT`).

Les commandes ci-dessous ont été testées sous Ubuntu (WSL 2).

1. Cloner le dépôt :

   ```bash
   git clone https://github.com/NadiaLilia-dev7/todo-fastapi.git
   cd todo-fastapi
   ```

2. Créer le fichier de configuration à partir du modèle :

   ```bash
   cp .env.example .env
   ```

3. Ouvrir `.env` et remplacer la valeur de `POSTGRES_PASSWORD` par un mot de passe de votre choix, par exemple le résultat de `openssl rand -hex 24`. Les autres valeurs peuvent rester telles quelles.

| Variable | Rôle |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Identifiants et nom de la base, créés au premier démarrage |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Adresse de la base vue depuis la machine (`localhost:5433`), utilisée par les tests |

`.env` est ignoré par Git et ne doit jamais être commité. PostgreSQL crée l'utilisateur et la base au premier démarrage seulement : pour changer les identifiants ensuite, il faut aussi les changer dans PostgreSQL.

## Lancement avec Docker

Depuis la racine du projet :

```bash
docker compose up -d --build
docker compose ps
```

`docker compose ps` doit afficher `postgres-todo` en état « healthy » et `api-todo` en état « Up ». Au démarrage, l'API applique les migrations Alembic, puis se lance.

- Documentation interactive : <http://localhost:8000/docs>
- Journaux de l'API : `docker compose logs -f api`
- Arrêt : `docker compose stop`. Les tâches sont conservées dans le volume Docker `todo-fastapi_todo_data` (le nom du dossier, suivi de `_todo_data`). Attention : `docker compose down -v` supprime ce volume, et donc les tâches.

`docker compose up` lit aussi `docker-compose.override.yml` : le code de `backend/` est monté dans le conteneur et l'API redémarre à chaque modification.

## Lancer les tests

Les tests tournent sur la machine, dans un environnement virtuel Python (venv). Ils utilisent le PostgreSQL du conteneur `db`, qui doit être démarré.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Résultat attendu : `27 passed`.

Les tests ne touchent pas à la base de l'application. Ils travaillent sur une base séparée (le nom de `POSTGRES_DB` suivi de `_test`), recréée à chaque lancement à partir des migrations. Le moindre avertissement de Python ou d'une bibliothèque fait échouer les tests : sinon, il passerait inaperçu dans la sortie de pytest.

## Structure

```text
todo-fastapi/
├── .env.example                 modèle du fichier .env
├── docker-compose.yml           services db (PostgreSQL) et api
├── docker-compose.override.yml  mode développement : code monté, redémarrage automatique
├── backend/
│   ├── Dockerfile               image de l'API
│   ├── requirements.txt         bibliothèques de l'API, versions figées
│   ├── requirements-dev.txt     bibliothèques de l'API et outils de test
│   ├── alembic/versions/        migrations de la base
│   ├── app/
│   │   ├── main.py              crée l'application et branche les routes
│   │   ├── api/                 routes HTTP
│   │   ├── crud/                lecture et écriture dans la base
│   │   ├── models/              tables (SQLAlchemy)
│   │   ├── schemas/             JSON accepté et renvoyé (Pydantic)
│   │   ├── core/                configuration et journaux
│   │   └── db/                  connexion à la base
│   └── tests/                   tests pytest
├── frontend/                    front React (en cours)
└── docs/                        documentation détaillée
```

## Choix techniques

1. **Routes et accès à la base séparés** (`app/api/` et `app/crud/`). La route gère le HTTP : adresse, codes de réponse. `crud` ne parle qu'à la base et renvoie `None` quand une tâche n'existe pas ; c'est la route qui répond 404. Chaque fichier a un seul rôle : on sait où chercher, et on peut modifier l'un sans casser l'autre.
2. **Validation des données reçues.** Pydantic refuse un titre vide (`min_length=1`), ainsi qu'un champ inconnu, par exemple `Description` avec une majuscule, au lieu de l'ignorer : une donnée ne peut pas se perdre sans erreur. Ces refus donnent une réponse 422. La base se protège aussi elle-même, même si on écrit directement en SQL : elle refuse un état inconnu (contrainte `CHECK`) et un titre absent (`NOT NULL`, qui refuse la valeur `NULL` mais pas un texte vide).
3. **Structure de la base versionnée avec Alembic, et testée.** Les tests construisent leur base à partir des migrations, puis les défont : une migration fausse fait échouer les tests. `alembic check` vérifie que le code et les migrations décrivent la même base.
4. **Instants en UTC, échéance sans fuseau.** `date_creation` et `date_maj` sont écrites par le serveur, en UTC : une heure UTC désigne un seul instant, sans heure d'été ni d'hiver. `date_echeance` est un simple jour du calendrier, pour que « le 20 novembre » reste le 20 novembre partout. La conversion à l'heure locale se fera dans le navigateur.
5. **Configuration vérifiée au démarrage, secrets hors du dépôt.** S'il manque une variable, l'API refuse de démarrer et nomme la variable, sans afficher de valeur. `.env` n'est pas dans Git. Dans Docker, l'API ne reçoit que les variables dont elle a besoin et ne tourne pas en administrateur (`root`).

## Limites actuelles

- **Pas d'authentification** : pas de comptes, et quiconque joint l'API peut lire, modifier ou supprimer toutes les tâches. Les ports ne sont ouverts que sur la machine elle-même (`127.0.0.1`) ; en l'état, l'API ne doit pas être exposée sur Internet.
- **Pas de CORS** : un front servi depuis une autre adresse (par exemple Vite sur `localhost:5173`) ne peut pas encore appeler l'API depuis le navigateur.
- **Espaces non nettoyés** : un titre ou une description faits uniquement d'espaces (`"   "`) sont acceptés tels quels.
- **Pas de filtre ni de pagination** : `GET /taches/` renvoie toutes les tâches.
- **Pas de modification partielle** : `PUT` remplace toute la tâche ; une `description` absente du corps est effacée.
- **Développement uniquement** : pas encore de configuration de production.
- **Tests du backend seulement**, lancés à la main : pas encore de tests du front ni d'intégration continue.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) : fonctionnement de l'API, rôle de chaque fichier, migrations, gestion des dates et feuille de route complète.
- [docs/FRONTEND.md](docs/FRONTEND.md) : cahier des charges et organisation du front React.
