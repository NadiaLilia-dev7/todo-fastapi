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
| Front | React + JavaScript (Vite, React Router) | ⏳ en préparation : voir [FRONTEND.md](FRONTEND.md) |

---

## 2. Ce qui tourne où

Chaque programme est à l'écoute sur son propre port. Tous tournent sur la machine de développement (Ubuntu sous WSL). Le front React est en préparation (voir [FRONTEND.md](FRONTEND.md)).

```
Navigateur
   │  ⏳ le front React (serveur Vite → port 5173)
   │  le JavaScript du front appellera l'API ↓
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
│   ├── ARCHITECTURE.md   ce document
│   └── FRONTEND.md       le cahier des charges et la cartographie du front
├── frontend/             ⏳ le front React (voir docs/FRONTEND.md)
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
| GET | `/taches/?terminee=…&dateEchMin=…&dateEchMax=…` | `getAllTache` | paramètres d'URL, tous facultatifs | `getTaches` | ⏳ filtres demandés par le front : `terminee=true` (état « Terminée ») ou `false` (tous les autres) ; échéance comprise entre `dateEchMin` et `dateEchMax` (bornes incluses) ; tri par `dateEch` puis `id` |
| GET | `/taches/compteurs?dateRef=AAAA-MM-JJ` | à nommer | `dateRef` : la date du jour **de l'utilisateur** | à créer | ⏳ `200` avec `{aujourdhui, prochainement, enRetard, terminees}`, comptés par PostgreSQL en une seule requête |
| PATCH | `/taches/{tache_id}` | à nommer | schéma de modification partielle (tous les champs facultatifs) | à créer | ⏳ ne modifie que les champs envoyés (cocher : `{"etat": "Terminée"}` ; décocher : `{"etat": "A faire"}`) ; un `null` explicite est refusé (`422`), sauf pour `description` ; `200`, `404`, `422` |

La documentation interactive est générée par FastAPI sur `http://127.0.0.1:8000/docs`.

**⏳ Piège d'ordre des routes.** FastAPI essaie les routes dans l'ordre où elles sont déclarées dans `main.py`. Si `GET /taches/{tache_id}` est déclarée avant `GET /taches/compteurs`, l'URL `/taches/compteurs` correspond à la première : FastAPI essaie de lire `"compteurs"` comme `tache_id`, échoue (ce n'est pas un entier) et répond `422`. La route `/taches/compteurs` doit donc être déclarée **avant** `/taches/{tache_id}`.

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
| `dateCre`, `dateMaj` | colonnes de `Tache` | `crud/tache.py` | ⏳ Passeront de `Date` à `DateTime(timezone=True)` (`timestamp with time zone` dans PostgreSQL) : ce sont des instants, enregistrés en UTC. `dateEch` reste une `Date`. Voir section 7. |

### `schemas/`

| Nom | Défini dans | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `Etat` | `tacheCreation.py` et `tacheMiseAJour.py` | champ `etat` des deux schémas | N'autorise que `"A faire"`, `"En Cours"`, `"Terminée"`, les valeurs attendues par le front. |
| `TacheCreation` | `tacheCreation.py` | `crud/tache.py` (type de `nouvelle_tache`), `main.py` (route POST) | Vérifie le JSON reçu pour créer une tâche ; remplit `dateCre` et `dateMaj` avec la date du jour. ⏳ `dateCre` et `dateMaj` seront retirés du schéma : aujourd'hui, un client peut les envoyer et imposer une fausse date. Le schéma ne gardera que `titre`, `description`, `etat`, `dateEch`, et c'est `crud` qui écrira les dates. ⏳ `description` deviendra facultative (voir ci-dessous). |
| `TacheMiseAJour` | `tacheMiseAJour.py` | `crud/tache.py` (type de `tache_modifiee`), `main.py` (route PUT) | Vérifie le JSON reçu pour modifier une tâche. Pas de `dateCre` : une modification ne change pas la date de création. ⏳ `dateMaj` sera retiré de la même façon, et écrit par `crud` ; `description` deviendra facultative. |
| schéma de réponse | à créer | `response_model` des routes | ⏳ Décrit exactement le JSON renvoyé : `id`, `titre`, `description`, `etat`, `dateEch` (date), `dateCre` et `dateMaj` (horodatages UTC). |
| schéma de modification partielle | à créer | route PATCH | ⏳ Les mêmes champs que `TacheMiseAJour`, tous facultatifs mais jamais nuls (sauf `description`) ; `crud` ne modifie que ceux qui ont été envoyés. Voir les deux pièges ci-dessous. |

⏳ **Description facultative (décidé par Nadia).** Dans les trois schémas d'entrée, `description: str | None = Field(default=None, min_length=1)` : `null` est accepté, la chaîne vide `""` est refusée (`422`). Une tâche sans description est donc toujours enregistrée `NULL`, jamais `""`, et aucun filtre n'a à tester les deux. Le front envoie `null` quand le champ est vide. La colonne accepte déjà `NULL` (migration `658d76614555`) : aucune migration n'est nécessaire.

**⏳ Deux pièges du schéma de modification partielle** (vérifiés avec Pydantic 2.14.3 et Python 3.12.3) :

1. **« Facultatif » ne veut pas dire « peut valoir `null` ».** Avec `titre: str | None = None`, le JSON `{"titre": null}` est accepté et `model_dump(exclude_unset=True)` renvoie `{'titre': None}` : `crud` effacerait le titre. Les champs qui ne doivent jamais être nuls gardent donc leur vrai type, avec une valeur par défaut :

   ```python
   titre: str = Field(default=None, min_length=1)
   description: str | None = Field(default=None, min_length=1)   # seule exception : peut valoir null
   etat: Etat = None
   dateEch: date = None
   ```

   Pydantic ne vérifie pas la valeur par défaut (un champ absent ne provoque pas d'erreur), mais il vérifie toute valeur envoyée : `{"titre": null}`, `{"etat": null}` et `{"dateEch": null}` reçoivent une réponse `422` (types `string_type`, `enum`, `date_type`). `crud` applique ensuite `model_dump(exclude_unset=True)` : les champs envoyés, et seulement eux.
2. **Garder `.value` pour `etat`, y compris dans PATCH.** `model_dump()` renvoie le membre de l'énumération (`Etat.TERMINEE`), pas son texte. En Python 3.12, `str(Etat.TERMINEE)` donne `'Etat.TERMINEE'` ; seul `Etat.TERMINEE.value` donne `'Terminée'`. `crud` remplace donc `etat` par sa `.value` avant d'écrire, comme le font déjà `createTache` et `updateTache`.

### `crud/tache.py`

| Fonction | Appelée par | Ce qu'elle fait | État |
|---|---|---|---|
| `createTache(nouvelle_tache, db)` | route `createTache` | Copie `nouvelle_tache` dans un objet `Tache`, `add`, `commit`, `refresh` (pour récupérer l'`id`), renvoie la tâche. En cas d'erreur : `rollback` puis `raise`. ⏳ Écrira `dateCre` et `dateMaj` elle-même, avec la même valeur `datetime.now(timezone.utc)`. | ✅ |
| `getTaches(db)` | route `getAllTache` | `db.query(Tache).order_by(Tache.id).all()` : toutes les lignes, triées par `id` (sans tri, PostgreSQL ne garantit aucun ordre). Lecture seule : ni `commit`, ni `refresh`, ni `rollback`. ⏳ Recevra les filtres `terminee`, `dateEchMin`, `dateEchMax` et triera par `dateEch` puis `id`. | ✅ |
| `getTache(tache_id, db)` | route `getTache` | `db.get(Tache, tache_id)` : renvoie la tâche, ou `None` si elle n'existe pas. C'est la route qui transforme ce `None` en réponse `404` : `crud` ne connaît pas HTTP. | ✅ |
| `updateTache(tache_id, tache_modifiee, db)` | route `updateTache` | Retrouve la ligne existante avec `db.get(Tache, tache_id)` (renvoie `None` si elle n'existe pas, et la route répond `404`), remplace ses valeurs par celles de `tache_modifiee` (sans toucher `dateCre`), puis `commit` : SQLAlchemy envoie un `UPDATE`. Pas de `add` : l'objet vient déjà de la base. ⏳ Écrira `dateMaj` elle-même, avec `datetime.now(timezone.utc)`. | ✅ |
| `deleteTache(tache_id, db)` | route `deleteTache` | `db.get` pour retrouver la tâche (`None` si elle n'existe pas), `db.delete` la met en attente de suppression, `commit` envoie le `DELETE`. Sans `commit`, rien ne serait supprimé alors que l'API répondrait 200. En cas d'erreur : `rollback` puis `raise`. | ✅ |
| à nommer (`tache_id`, modifications, `db`) | route PATCH | `db.get` (`None` : la route répond `404`) ; `donnees = modifications.model_dump(exclude_unset=True)` ; si `etat` est présent, il est remplacé par sa `.value` ; chaque champ reçu est appliqué à la tâche ; `dateMaj = datetime.now(timezone.utc)` ; `commit`, `refresh`. En cas d'erreur : `rollback` puis `raise`. | ⏳ |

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

## 7. Dates, heures et fuseaux horaires

⏳ Règles adoptées pour que l'API fonctionne pour un utilisateur à Paris, à Montréal ou à Tokyo, changements d'heure compris. Elles s'appliquent avec la migration et les modifications de `schemas/` et `crud/` décrites plus haut.

L'API manipule **deux sortes de dates**, qui ne se traitent pas de la même façon :

| Champ | Ce qu'il représente | Python | PostgreSQL | JSON | Écrit par |
|---|---|---|---|---|---|
| `dateEch` | un jour du calendrier de l'utilisateur (« à faire le 20 novembre ») | `date` | `date` | `"2026-11-20"` | l'utilisateur |
| `dateCre`, `dateMaj` | un instant précis (« créée à ce moment-là ») | `datetime` avec fuseau UTC | `timestamp with time zone` | `"2026-11-18T21:30:00Z"` | le serveur (`crud`) |

1. **Les instants sont enregistrés en UTC.** UTC n'a ni heure d'été ni heure d'hiver : une heure UTC désigne un seul instant, sans ambiguïté. `crud` utilise `datetime.now(timezone.utc)`, jamais `datetime.now()` (heure de la machine, qui dépend de son réglage) ni `datetime.utcnow()` (heure sans fuseau, déclarée obsolète depuis Python 3.12).
2. **La conversion à l'heure locale se fait uniquement à l'affichage, dans le navigateur.** Le navigateur connaît le fuseau de l'appareil et ses règles de changement d'heure. `Intl.DateTimeFormat` s'en sert : la même valeur `2026-11-18T21:30:00Z` s'affiche 22:30 à Paris (UTC+1 en hiver), 16:30 à Montréal (UTC−5), et 06:30 le 19 novembre à Tokyo (UTC+9). Le serveur ne fait jamais ce calcul : il n'a pas besoin de connaître les fuseaux, et ne peut donc pas se tromper de règle.
3. **`dateEch` n'a pas de fuseau.** Le 20 novembre est le 20 novembre partout. La transformer en instant (minuit UTC) la ferait afficher le 19 sur le continent américain.
4. **« Aujourd'hui » est fourni par le navigateur.** Pour les filtres et les compteurs, l'API reçoit la date du jour de l'utilisateur (`dateEchMin`, `dateEchMax`, `dateRef`) au lieu de la calculer : à 0 h 30 à Paris, un serveur réglé sur UTC est encore la veille.
5. **Aucune API externe.** Le fuseau de l'utilisateur vient de son navigateur ; le serveur n'en a pas besoin.

---

## 8. Configuration et secrets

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

## 9. Base de données et migrations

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
| ⏳ à créer | `dateCre` et `dateMaj` : `date` → `timestamp with time zone`. Le fichier généré doit être relu et complété : dans `op.alter_column`, l'option `postgresql_using='"dateCre"::timestamp AT TIME ZONE \'UTC\''` convertit les lignes existantes en minuit UTC du jour enregistré ; `downgrade` fait l'inverse avec `("dateCre" AT TIME ZONE 'UTC')::date`. Même chose pour `dateMaj`. Sans conversion explicite, PostgreSQL utiliserait le fuseau réglé sur le serveur, qui dépend de la machine. |

Une migration déjà appliquée ne se modifie plus : on en crée une nouvelle.

---

## 10. Lancer le projet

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

### ⏳ L'API dans Docker : quatre réglages à prévoir

1. **L'adresse de la base change.** Depuis la machine, la base est sur `localhost:5433` (le port publié). Depuis le conteneur `api`, `localhost` désigne le conteneur `api` lui-même : la base y est joignable par son nom de service et son port **interne**, `db:5432`. Aujourd'hui, `POSTGRES_PORT=5433` sert à la fois au port publié et à l'adresse de connexion. Le service `api` les surchargera donc dans sa rubrique `environment` (`POSTGRES_HOST=db`, `POSTGRES_PORT=5432`), qui l'emporte sur le `.env`.
2. **uvicorn écoute sur `0.0.0.0`** (`--host 0.0.0.0`). Dans un conteneur, un serveur qui n'écoute que sur `127.0.0.1` refuse les requêtes transmises par Docker, qui arrivent par la carte réseau du conteneur. Le port reste publié sur `127.0.0.1` de la machine dans `docker-compose.yml`.
3. **En production, derrière nginx, `root_path="/api"`** (option `--root-path /api` d'uvicorn). nginx reçoit `/api/taches/`, retire le préfixe et transmet `/taches/` à `api:8000`. `root_path` indique à FastAPI son adresse publique, pour que la documentation `/api/docs` charge `/api/openapi.json`.
4. **Les clients appellent les chemins exacts** (`/taches/` avec la barre oblique finale, `/taches/4` sans). Sinon FastAPI répond par une redirection construite avec l'adresse qu'il voit, `http://api:8000/…`, que le navigateur ne peut pas joindre.

---

## 11. Bonnes pratiques appliquées

- **Une responsabilité par fichier** : routes (`main.py`), accès aux données (`crud/`), structure des tables (`models/`), validation (`schemas/`), connexion (`db/`).
- **Validation à l'entrée** : tout ce qui arrive du front passe par un schéma Pydantic avant d'atteindre la base.
- **Aucun secret dans le code ni dans Git** : `.env` ignoré, `.env.example` publié.
- **Environnement reproductible** : versions figées dans `requirements.txt`, base lancée par `docker-compose.yml`.
- **Structure de la base versionnée** avec Alembic.
- **Sessions toujours fermées** (`get_db` avec `finally`) et **transactions annulées en cas d'erreur** (`rollback` puis `raise`, pour ne jamais masquer une erreur).

---

## 12. Feuille de route

- [x] Routes FastAPI et schémas Pydantic
- [x] Modèle SQLAlchemy et migration Alembic
- [x] PostgreSQL dans Docker, configuration par `.env`
- [x] POST `/taches/` branché sur `crud`, répond `201` (créé)
- [x] PUT `/taches/{tache_id}` branché sur `crud`, répond `200`
- [x] GET `/taches/` branché sur `crud`, liste triée par `id`
- [x] GET `/taches/{tache_id}` branché sur `crud`, `404` si la tâche n'existe pas
- [x] PUT : `404` si la tâche n'existe pas
- [x] DELETE branché sur `crud`, avec `404`
- [x] Cahier des charges du front validé ([FRONTEND.md](FRONTEND.md)) ; décision : description facultative (2026-11-18)
- [x] Ce document mis à jour : l'ancien front (HTML/JS) n'y est plus décrit

### Étape 2 — Git et GitHub

- [ ] Historique réécrit : ancien front retiré de tous les commits, auteur des commits corrigé (adresse « noreply » GitHub)
- [ ] Dépôt privé sur GitHub et premier envoi ; ensuite, un envoi à la fin de chaque étape

### Étape 3 — L'API dans Docker

- [ ] `docker compose up` lance la base et l'API (`db:5432`, `0.0.0.0`, `alembic upgrade head` au démarrage ; `root_path` en production)

### Étape 4 — Le contrat de l'API, avant le front

- [ ] Tests automatiques (pytest + TestClient) sur une **base de test dédiée** : `get_db` remplacé par `app.dependency_overrides`, jamais exécutés sur la base `apitache`
- [ ] `dateCre` et `dateMaj` retirés des schémas d'entrée, écrits par `crud` en UTC — avec leurs tests
- [ ] Migration : `dateCre` et `dateMaj` en `timestamp with time zone`, conversion explicite des lignes existantes — avec ses tests
- [ ] Description facultative dans les schémas : `null` accepté, chaîne vide refusée — avec ses tests
- [ ] Regrouper `Etat` dans un seul fichier (il est défini deux fois)
- [ ] `response_model` sur les routes, pour contrôler exactement ce que l'API renvoie

### Étape 5 — Au moment où le front en a besoin (chaque route avec ses tests)

- [ ] Brancher le front sur l'API (CORS, origines lues dans le `.env`)
- [ ] Filtres `terminee`, `dateEchMin`, `dateEchMax` sur `GET /taches/`, tri par `dateEch` puis `id`
- [ ] `GET /taches/compteurs?dateRef=…`, déclarée avant `/taches/{tache_id}`
- [ ] `PATCH /taches/{tache_id}` (modification partielle : champs absents ignorés, `null` refusé sauf pour `description`, `.value` pour `etat`)

### Étapes 6 et 7

- [ ] Toute l'application (base, API, front) lancée par `docker compose up`
- [ ] README
