# Architecture de l'API Todo

Ce document explique comment le projet est construit : ce qui tourne où, le rôle de chaque fichier, et surtout **quelle fonction est définie où et qui l'appelle**. Il est mis à jour à chaque étape du projet, dans le même commit que le code.

Légende des états : ✅ fait et utilisé · ⏳ prévu, pas encore branché

---

## 1. Le projet en bref

Une API REST qui permet de créer, lire, modifier et supprimer des tâches (CRUD). Les tâches sont stockées dans PostgreSQL.

| Couche | Outil | Version |
|---|---|---|
| API | FastAPI, lancée par uvicorn | 0.162.5 / 0.54.0 |
| Validation des données reçues | Pydantic | 2.14.3 |
| Accès à la base (ORM) | SQLAlchemy | 2.1.8 |
| Pilote PostgreSQL | psycopg2-binary | 2.9.13 |
| Migrations | Alembic | 1.20.1 |
| Base de données | PostgreSQL, dans Docker | 17 |
| Configuration | python-dotenv + fichier `.env` | 1.2.4 |
| Front | HTML / JS sans framework | provisoire, remplacé par un front React |

---

## 2. Ce qui tourne où

Trois programmes, chacun à l'écoute sur son propre port. Tous tournent sur la machine de développement (Ubuntu sous WSL).

```
Navigateur
   │  le front (HTML/JS) est servi par Go Live  → port 5500
   │  le JavaScript du front appelle l'API ↓
uvicorn  →  application FastAPI (main.py)       → port 8000
   │  SQLAlchemy + psycopg2 ↓
Docker : conteneur postgres-todo (PostgreSQL 17) → port 5433 de la machine
                                                    (5432 à l'intérieur du conteneur)
```

- La base tourne dans Docker (`docker-compose.yml`). Ses données sont gardées dans le volume `todo_data`.
- L'API tourne directement avec `uvicorn --reload` pendant le développement : chaque modification du code est prise en compte immédiatement. ⏳ Elle sera aussi mise dans Docker, pour que `docker compose up` lance tout le projet.

---

## 3. Arborescence

```
todo_fastapi/
├── .env                  secrets et réglages locaux (jamais dans Git)
├── .env.example          modèle du .env, sans mot de passe (dans Git)
├── .gitignore            ce que Git ignore : venv/, __pycache__/, .env
├── docker-compose.yml    lance PostgreSQL dans Docker
├── docs/
│   └── ARCHITECTURE.md   ce document
├── frontend/             le front (index.html, detail.html, js/, style/, data/)
└── backend/              ← uvicorn et alembic se lancent depuis ce dossier
    ├── venv/             bibliothèques Python du projet (jamais dans Git)
    ├── requirements.txt  liste des bibliothèques et de leurs versions
    ├── main.py           les routes de l'API + get_db
    ├── db/database.py    la connexion : DATABASE_URL, engine, SessionLocal, Base
    ├── models/tache.py   la table tache (modèle SQLAlchemy)
    ├── schemas/
    │   ├── tacheCreation.py   JSON accepté pour créer une tâche
    │   └── tacheMiseAJour.py  JSON accepté pour modifier une tâche
    ├── crud/tache.py     les actions sur la table : créer, lire, modifier, supprimer
    ├── alembic.ini       réglages d'Alembic (sans adresse de base : elle vient du .env)
    └── alembic/
        ├── env.py        montre les modèles et l'adresse de la base à Alembic
        └── versions/     un fichier par migration
```

**Pourquoi séparer `main.py` et `crud/` :** `main.py` gère le HTTP (URL, méthodes, codes de réponse) ; `crud/` gère uniquement la base. Chaque fichier a une seule responsabilité : on peut modifier l'un sans casser l'autre, et on sait toujours où chercher.

---

## 4. Les routes de l'API

| Méthode | URL | Route (`main.py`) | Données reçues | Appelle (`crud/tache.py`) | État |
|---|---|---|---|---|---|
| GET | `/` | `tache_racine` | — | — | ✅ message d'accueil |
| GET | `/taches/` | `getAllTache` | — | `getTaches` | ✅ répond `200` avec la liste des tâches, triée par `id` |
| GET | `/taches/{tache_id}` | `getTache` | — | `getTache` | ✅ `200` avec la tâche, `404` si elle n'existe pas |
| POST | `/taches/` | `createTache` | `TacheCreation` | `createTache` | ✅ répond `201` avec la tâche et son `id` |
| PUT | `/taches/{tache_id}` | `updateTache` | `TacheMiseAJour` | `updateTache` | ✅ `200` avec la tâche modifiée, `404` si elle n'existe pas |
| DELETE | `/taches/{tache_id}` | `deleteTache` | — | `deleteTache` | ✅ `200` avec la tâche supprimée, `404` si elle n'existe pas |

La documentation interactive est générée par FastAPI sur `http://127.0.0.1:8000/docs`.

---

## 5. Cartographie : qui est défini où, et qui l'appelle

### `db/database.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `DATABASE_URL` | variable | `database.py` (`create_engine`), `alembic/env.py` (`set_main_option`) | Adresse complète de la base, assemblée à partir du `.env`. Définie à un seul endroit pour ne jamais recopier le mot de passe. |
| `engine` | objet SQLAlchemy | `database.py` (`SessionLocal`) | Sait joindre PostgreSQL et gère le pool de connexions (5 + 10 en renfort par défaut). |
| `SessionLocal` | fabrique de sessions | `main.py` (`get_db`) | Crée une nouvelle session à chaque requête. |
| `Base` | classe mère | `models/tache.py`, `alembic/env.py` (`Base.metadata`) | Toute classe qui hérite de `Base` devient une table. `Base.metadata` contient la liste des tables, lue par Alembic. |

### `models/tache.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `Tache` | classe (modèle SQLAlchemy) | `crud/tache.py`, `alembic/env.py` | Représente une ligne de la table `tache`. SQLAlchemy ne sait enregistrer que des objets de ce type. L'import dans `env.py` est indispensable : sans lui, Alembic ne voit pas la table. |

### `schemas/`

| Nom | Défini dans | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `Etat` | `tacheCreation.py` et `tacheMiseAJour.py` | champ `etat` des deux schémas | N'autorise que `"A faire"`, `"En Cours"`, `"Terminée"`, les valeurs attendues par le front. |
| `TacheCreation` | `tacheCreation.py` | `crud/tache.py` (type de `nouvelle_tache`), `main.py` (route POST) | Vérifie le JSON reçu pour créer une tâche ; remplit `dateCre` et `dateMaj` avec la date du jour. |
| `TacheMiseAJour` | `tacheMiseAJour.py` | `crud/tache.py` (type de `tache_modifiee`), `main.py` (route PUT) | Vérifie le JSON reçu pour modifier une tâche. Pas de `dateCre` : une modification ne change pas la date de création. |

### `crud/tache.py`

| Fonction | Appelée par | Ce qu'elle fait | État |
|---|---|---|---|
| `createTache(nouvelle_tache, db)` | route `createTache` | Copie `nouvelle_tache` dans un objet `Tache`, `add`, `commit`, `refresh` (pour récupérer l'`id`), renvoie la tâche. En cas d'erreur : `rollback` puis `raise`. | ✅ |
| `getTaches(db)` | route `getAllTache` | `db.query(Tache).order_by(Tache.id).all()` : toutes les lignes, triées par `id` (sans tri, PostgreSQL ne garantit aucun ordre). Lecture seule : ni `commit`, ni `refresh`, ni `rollback`. | ✅ |
| `getTache(tache_id, db)` | route `getTache` | `db.get(Tache, tache_id)` : renvoie la tâche, ou `None` si elle n'existe pas. C'est la route qui transforme ce `None` en réponse `404` : `crud` ne connaît pas HTTP. | ✅ |
| `updateTache(tache_id, tache_modifiee, db)` | route `updateTache` | Retrouve la ligne existante avec `db.get(Tache, tache_id)` (renvoie `None` si elle n'existe pas, et la route répond `404`), remplace ses valeurs par celles de `tache_modifiee` (sans toucher `dateCre`), puis `commit` : SQLAlchemy envoie un `UPDATE`. Pas de `add` : l'objet vient déjà de la base. | ✅ |
| `deleteTache(tache_id, db)` | route `deleteTache` | `db.get` pour retrouver la tâche (`None` si elle n'existe pas), `db.delete` la met en attente de suppression, `commit` envoie le `DELETE`. Sans `commit`, rien ne serait supprimé alors que l'API répondrait 200. En cas d'erreur : `rollback` puis `raise`. | ✅ |

### `main.py`

| Nom | Appelé par | Pourquoi il existe |
|---|---|---|
| `get_db()` | **FastAPI**, via `Depends(get_db)` dans les routes | Ouvre une session au début de la requête (`yield db`) et la ferme à la fin (`finally: db.close()`), même en cas d'erreur. Sans fermeture, les connexions ne reviennent pas dans le pool et l'API se bloque. |
| `app` | les décorateurs `@app.get`, `@app.post`… et **uvicorn** (`uvicorn main:app`) | L'application FastAPI. |
| les routes (`tache_racine`, `getAllTache`, `getTache`, `createTache`, `updateTache`, `deleteTache`) | **FastAPI**, quand une requête arrive sur leur URL | Reçoivent la requête, appellent la fonction de `crud`, renvoient la réponse. |

### Trois pièges de lecture

1. **Les routes et `get_db` ne sont appelées nulle part dans le code.** C'est FastAPI qui les appelle quand une requête arrive.
2. **`main.py` et `crud/tache.py` ont des fonctions de même nom** (`createTache`, `getTache`…). Ce sont deux fonctions différentes. `main.py` fait `import crud.tache` et appelle `crud.tache.createTache(...)` avec le nom complet. Avec `from crud.tache import createTache`, la route `def createTache` de `main.py` remplacerait la fonction importée, et la route s'appellerait elle-même.
3. **Deux mondes portent le nom « tâche ».** `TacheCreation` / `TacheMiseAJour` (Pydantic) décrivent le JSON qui **entre** dans l'API. `Tache` (SQLAlchemy) décrit une **ligne de la table**. `crud` passe de l'un à l'autre : `Tache(titre=nouvelle_tache.titre, ...)`. C'est pour ça que les noms de champs sont identiques des deux côtés (`dateEch` partout).

---

## 6. Le trajet d'une requête : créer une tâche

```
Front : POST /taches/  {"titre": "Courses", "description": "lait", "etat": "A faire", "dateEch": "2026-11-20"}
 → FastAPI vérifie le JSON avec TacheCreation            schemas/tacheCreation.py   (sinon : erreur 422)
 → FastAPI appelle get_db() → SessionLocal()             main.py → db/database.py
 → FastAPI appelle la route createTache(nouvelle_tache, db)   main.py
     → crud.tache.createTache(nouvelle_tache, db)             crud/tache.py
         → Tache(...) puis add, commit, refresh          models/tache.py + SQLAlchemy
         → INSERT INTO tache ... → PostgreSQL (Docker)   via psycopg2, port 5433
     ← la tâche, avec l'id créé par PostgreSQL
 ← FastAPI la renvoie au front en JSON
 → get_db() reprend après yield → db.close()
```

---

## 7. Configuration et secrets

Toutes les valeurs propres à une machine sont dans `.env`, à la racine du projet :

| Variable | Lue par | Rôle |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | `docker-compose.yml` (création de la base au premier démarrage) et `db/database.py` | Identifiants de la base |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `db/database.py`, et `docker-compose.yml` pour le port | Où joindre la base |

- `load_dotenv()` (dans `database.py`) cherche le `.env` en remontant les dossiers depuis `backend/db/`.
- Alembic n'a pas sa propre adresse : `env.py` reprend `DATABASE_URL` avec `config.set_main_option("sqlalchemy.url", DATABASE_URL)`.
- Le mot de passe est généré avec `openssl rand -hex 24` : uniquement des chiffres et des lettres a-f, pour ne pas casser l'adresse de connexion ni la configuration d'Alembic.
- Les variables du `.env` ne servent à Docker qu'au **premier démarrage** du conteneur. Changer le mot de passe ensuite demande de le changer aussi dans la base.

---

## 8. Base de données et migrations

La structure des tables n'est jamais modifiée à la main : elle passe par Alembic.

```bash
# depuis backend/, venv activé
alembic revision --autogenerate -m "description du changement"   # écrit un fichier dans alembic/versions/
# relire le fichier généré, puis :
alembic upgrade head                                             # applique les migrations à la base
alembic current                                                  # affiche la migration appliquée
```

| Migration | Contenu |
|---|---|
| `658d76614555_creation_table_tache` | Crée la table `tache` (7 colonnes) et l'index `ix_tache_id` |

Une migration déjà appliquée ne se modifie plus : on en crée une nouvelle.

---

## 9. Lancer le projet

```bash
# 1. la base (depuis todo_fastapi/)
cp .env.example .env          # puis remplir POSTGRES_PASSWORD
docker compose up -d
docker compose ps             # postgres-todo doit être « Up »

# 2. l'API (depuis todo_fastapi/backend/)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload     # puis ouvrir http://127.0.0.1:8000/docs
```

---

## 10. Bonnes pratiques appliquées

- **Une responsabilité par fichier** : routes (`main.py`), accès aux données (`crud/`), structure des tables (`models/`), validation (`schemas/`), connexion (`db/`).
- **Validation à l'entrée** : tout ce qui arrive du front passe par un schéma Pydantic avant d'atteindre la base.
- **Aucun secret dans le code ni dans Git** : `.env` ignoré, `.env.example` publié.
- **Environnement reproductible** : versions figées dans `requirements.txt`, base lancée par `docker-compose.yml`.
- **Structure de la base versionnée** avec Alembic.
- **Sessions toujours fermées** (`get_db` avec `finally`) et **transactions annulées en cas d'erreur** (`rollback` puis `raise`, pour ne jamais masquer une erreur).

---

## 11. Feuille de route

- [x] Routes FastAPI et schémas Pydantic
- [x] Modèle SQLAlchemy et migration Alembic
- [x] PostgreSQL dans Docker, configuration par `.env`
- [x] POST `/taches/` branché sur `crud`, répond `201` (créé)
- [x] PUT `/taches/{tache_id}` branché sur `crud`, répond `200`
- [x] GET `/taches/` branché sur `crud`, liste triée par `id`
- [x] GET `/taches/{tache_id}` branché sur `crud`, `404` si la tâche n'existe pas
- [x] PUT : `404` si la tâche n'existe pas
- [x] DELETE branché sur `crud`, avec `404`
- [ ] `response_model` sur les routes, pour contrôler exactement ce que l'API renvoie
- [ ] Regrouper `Etat` dans un seul fichier (il est défini deux fois)
- [ ] Brancher le front sur l'API (CORS)
- [ ] Tests automatiques (pytest + TestClient)
- [ ] API dans Docker : `docker compose up` lance tout le projet
- [ ] README
