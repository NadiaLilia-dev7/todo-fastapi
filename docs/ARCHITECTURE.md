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
| Configuration (`.env` et variables d'environnement, vérifiées au démarrage) | pydantic-settings | 2.16.3 |
| Front | React + TypeScript 5.9.3 + Tailwind CSS 4.3.5 (Vite, React Router) | ⏳ en préparation : voir [FRONTEND.md](FRONTEND.md) |

---

## 2. Ce qui tourne où

La base et l'API tournent dans Docker, sur la machine de développement (Ubuntu sous WSL), et `docker compose up -d` lance les deux. Le front React est en préparation (voir [FRONTEND.md](FRONTEND.md)).

```
Navigateur
   │  ⏳ le front React (serveur Vite → port 5173)
   │  le JavaScript du front appellera l'API sur http://localhost:8000 ↓
Docker, réseau privé du projet
├── conteneur api-todo (image todo-api : Python 3.12, FastAPI) → 127.0.0.1:8000 de la machine
│      │  SQLAlchemy + psycopg2, adresse db:5432 ↓
└── conteneur postgres-todo (PostgreSQL 17.12)                → 127.0.0.1:5433 de la machine
                                                                 (5432 dans le réseau Docker)
```

- **Ordre de démarrage** : l'API attend que la base soit « healthy » (vérification `pg_isready` toutes les 5 secondes), applique les migrations (`alembic upgrade head`), puis lance uvicorn. Si la base est déjà à jour, Alembic ne fait rien.
- **Les données** sont dans le volume `todo_data` : un conteneur peut être supprimé et recréé sans perte.
- **Mode développement** : `docker compose up` lit automatiquement `docker-compose.override.yml`. Le dossier `backend/` y est monté dans le conteneur et uvicorn tourne avec `--reload` : une modification du code est prise en compte en une seconde, sans reconstruire l'image. Le `venv` monté est masqué par un volume vide, sinon le rechargement surveillerait ses 1 247 fichiers Python (22 % de processeur mesurés, contre 1 % une fois masqué).

---

## 3. Arborescence

```
todo_fastapi/
├── .env                  secrets et réglages locaux (jamais dans Git)
├── .env.example          modèle du .env, sans mot de passe (dans Git)
├── .gitignore            ce que Git ignore : venv/, __pycache__/, .env
├── docker-compose.yml    lance la base (db) et l'API (api) dans Docker
├── docker-compose.override.yml  réglages de développement, lus automatiquement : code monté, --reload
├── docs/
│   ├── ARCHITECTURE.md   ce document
│   └── FRONTEND.md       le cahier des charges et la cartographie du front
├── frontend/             le front React : Vite, React, TypeScript, Tailwind CSS, React Router (détail dans docs/FRONTEND.md)
└── backend/              ← uvicorn, alembic et pytest se lancent depuis ce dossier
    ├── venv/             bibliothèques Python du projet (jamais dans Git)
    ├── requirements.txt  liste des bibliothèques et de leurs versions
    ├── requirements-dev.txt  outils de développement (pytest, httpx2), versions figées, jamais dans l'image
    ├── Dockerfile        recette de l'image de l'API (Python 3.12.16, utilisateur api, migrations puis uvicorn)
    ├── .dockerignore     ce qui n'entre jamais dans l'image : venv/, __pycache__/, .env, tests/, pytest.ini, requirements-dev.txt
    ├── pytest.ini        réglages de pytest : où sont les tests, d'où importer le code ; un avertissement fait échouer les tests
    ├── app/              ← le code de l'API : un seul paquet Python
    │   ├── __init__.py   fait de app/ un paquet (idem dans chaque sous-dossier)
    │   ├── main.py       le point d'entrée : crée l'application et branche les routeurs
    │   ├── api/
    │   │   ├── accueil.py    la route d'accueil (GET /)
    │   │   └── taches.py     les routes des tâches, dans un APIRouter (préfixe /taches)
    │   ├── core/config.py    la configuration : Settings (variables typées), adresse de la base
    │   ├── core/journaux.py  la configuration des journaux : date, niveau et module sur chaque ligne
    │   ├── db/database.py    la connexion : engine, SessionLocal, Base, get_db
    │   ├── models/tache.py   la table tache (SQLAlchemy 2 : Mapped, contrainte sur l'état)
    │   ├── schemas/tache.py  Etat et les schémas Pydantic : JSON accepté (création, modification) et renvoyé (TacheLecture)
    │   └── crud/
    │       ├── __init__.py   charge crud.tache, pour que « from app import crud » suffise
    │       └── tache.py      les actions sur la table : créer, lire, modifier, supprimer
    ├── tests/
    │   ├── conftest.py   base de test apitache_test : recréée, construite par les migrations, garde-fou, table vidée avant chaque test
    │   ├── test_migrations.py  le modèle et les migrations décrivent-ils la même base ? (alembic check)
    │   ├── test_journaux.py  une erreur de base est journalisée et annulée ; les valeurs SQL restent cachées
    │   └── test_taches.py  11 tests des 6 routes (200, 201, 404, 422)
    ├── alembic.ini       réglages d'Alembic (sans adresse de base : elle vient du .env)
    └── alembic/
        ├── env.py        montre les modèles et l'adresse de la base à Alembic
        └── versions/     un fichier par migration
```

**Pourquoi séparer `app/api/` et `app/crud/` :** `app/api/taches.py` gère le HTTP (URL, méthodes, codes de réponse) ; `app/crud/` gère uniquement la base. `app/main.py` ne fait qu'assembler. Chaque fichier a une seule responsabilité : on peut modifier l'un sans casser l'autre, et on sait toujours où chercher.

---

## 4. Les routes de l'API

| Méthode | URL | Route (`app/api/taches.py`) | Données reçues | Appelle (`app/crud/tache.py`) | État |
|---|---|---|---|---|---|
| GET | `/` | `accueil` (dans `app/api/accueil.py`) | — | — | ✅ message d'accueil |
| GET | `/taches/` | `lister_taches` | — | `lister_taches` | ✅ répond `200` avec la liste des tâches, triée par `id` |
| GET | `/taches/{tache_id}` | `lire_tache` | — | `lire_tache` | ✅ `200` avec la tâche, `404` si elle n'existe pas |
| POST | `/taches/` | `creer_tache` | `TacheCreation` | `creer_tache` | ✅ répond `201` avec la tâche et son `id` |
| PUT | `/taches/{tache_id}` | `modifier_tache` | `TacheMiseAJour` | `modifier_tache` | ✅ `200` avec la tâche modifiée, `404` si elle n'existe pas |
| DELETE | `/taches/{tache_id}` | `supprimer_tache` | — | `supprimer_tache` | ✅ `200` avec la tâche supprimée, `404` si elle n'existe pas |
| GET | `/taches/?terminee=…&date_echeance_min=…&date_echeance_max=…` | `lister_taches` | paramètres d'URL, tous facultatifs | `lister_taches` | ⏳ filtres demandés par le front : `terminee=true` (état « Terminée ») ou `false` (tous les autres) ; échéance comprise entre `date_echeance_min` et `date_echeance_max` (bornes incluses) ; tri par `date_echeance` puis `id` |
| GET | `/taches/compteurs?date_ref=AAAA-MM-JJ` | à nommer | `date_ref` : la date du jour **de l'utilisateur** | à créer | ⏳ `200` avec `{aujourdhui, prochainement, en_retard, terminees}`, comptés par PostgreSQL en une seule requête |
| PATCH | `/taches/{tache_id}` | à nommer | schéma de modification partielle (tous les champs facultatifs) | à créer | ⏳ ne modifie que les champs envoyés (cocher : `{"etat": "terminee"}` ; décocher : `{"etat": "a_faire"}`) ; un `null` explicite est refusé (`422`), sauf pour `description` ; `200`, `404`, `422` |

Chaque route décrit sa réponse avec `response_model=TacheLecture` (une liste pour `GET /taches/`) : FastAPI renvoie exactement ces champs et les affiche dans la documentation, avec le `404` des routes qui visent une tâche précise. La documentation interactive est générée par FastAPI sur `http://127.0.0.1:8000/docs`.

**⏳ Piège d'ordre des routes.** FastAPI essaie les routes dans l'ordre où elles sont déclarées dans `app/api/taches.py`. Si `GET /taches/{tache_id}` est déclarée avant `GET /taches/compteurs`, l'URL `/taches/compteurs` correspond à la première : FastAPI essaie de lire `"compteurs"` comme `tache_id`, échoue (ce n'est pas un entier) et répond `422`. La route `/taches/compteurs` doit donc être déclarée **avant** `/taches/{tache_id}`.

---

## 5. Cartographie : qui est défini où, et qui l'appelle

### `app/core/config.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `FICHIER_ENV` | chemin | `Settings` | Chemin du `.env` à la racine du projet, calculé à partir de `config.py` et non du dossier courant : il est trouvé d'où qu'on lance l'API, Alembic ou pytest. Dans le conteneur, ce fichier n'existe pas et les variables viennent de Compose. |
| `Settings` | classe (pydantic-settings) | `config.py` | Déclare chaque variable avec son type (`postgres_port: int`). S'il en manque une, l'API refuse de démarrer avec un message qui la nomme, sans afficher aucune valeur (`hide_input_in_errors`). Les clés du `.env` qu'elle ne connaît pas sont ignorées (`extra="ignore"`). |
| `settings` | instance de `Settings` | `app/db/database.py`, `alembic/env.py`, `tests/conftest.py` | La configuration, lue une seule fois au démarrage. |
| `settings.database_url` | propriété | les trois fichiers ci-dessus | Adresse de la base, construite avec `URL.create()`, qui protège les caractères spéciaux du mot de passe. Définie à un seul endroit. Affichée, elle masque le mot de passe (`***`). |

### `app/core/journaux.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `configurer_journaux()` | fonction | `app/main.py`, une seule fois au démarrage | Règle les journaux pour toute l'application : la date, le niveau et le module sur chaque ligne. Les modules `app.*` écrivent à partir de INFO, les bibliothèques à partir de WARNING : SQLAlchemy n'écrit donc jamais les requêtes SQL ni leurs valeurs. Sans elle, uvicorn ne règle que ses propres journaux, et ceux de l'application sortiraient sans date, ni niveau, ni module. |

Chaque module qui écrit des journaux a son propre `logger = logging.getLogger(__name__)` : le nom du module (`app.crud.tache`) apparaît alors sur chaque ligne. On n'y écrit jamais de mot de passe, ni le contenu d'une requête.

### `app/db/database.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `engine` | objet SQLAlchemy | `database.py` (`SessionLocal`) | Sait joindre PostgreSQL, à l'adresse `settings.database_url`, et gère le pool de connexions (5 + 10 en renfort par défaut). `hide_parameters=True` : les valeurs des requêtes (titres, descriptions…) ne sont jamais recopiées dans les messages d'erreur, donc jamais dans les journaux. |
| `SessionLocal` | fabrique de sessions | `get_db` (même fichier) | Crée une nouvelle session à chaque requête. |
| `get_db()` | fonction (dépendance FastAPI) | **FastAPI**, via `Depends(get_db)` dans les routes de `app/api/taches.py` | Ouvre une session au début de la requête (`yield db`) et la ferme à la fin (`finally: db.close()`), même en cas d'erreur. Sans fermeture, les connexions ne reviennent pas dans le pool et l'API se bloque. |
| `Base` | classe mère | `app/models/tache.py`, `alembic/env.py` (`Base.metadata`) | Toute classe qui hérite de `Base` devient une table. `Base.metadata` contient la liste des tables, lue par Alembic. |

### `app/models/tache.py`

| Nom | Type | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `Tache` | classe (modèle SQLAlchemy) | `app/crud/tache.py`, `alembic/env.py` | Représente une ligne de la table `tache`. SQLAlchemy ne sait enregistrer que des objets de ce type. L'import dans `env.py` est indispensable : sans lui, Alembic ne voit pas la table. |
| colonnes de `Tache` | `Mapped[...]` | `app/crud/tache.py` | `id` : clé primaire, sans `index=True` (la clé primaire a déjà son index, `tache_pkey`) ; `titre`, `etat` : `Mapped[str]` (NOT NULL) ; `description` : `Mapped[str | None]` (NULL accepté) ; `date_echeance` : `Mapped[date]` ; `date_creation`, `date_maj` : `mapped_column(DateTime(timezone=True))`, des instants en UTC. Ce `timezone=True` est explicite : `Mapped[datetime]` seul donnerait un timestamp *without* time zone, sans prévenir. |
| `ck_tache_etat` | contrainte CHECK | base PostgreSQL | La base refuse tout état autre que `a_faire`, `en_cours`, `terminee`, même si on écrit en SQL sans passer par l'API. |

✅ **Style SQLAlchemy 2.** `Base` hérite de `DeclarativeBase`, et chaque colonne est déclarée avec `Mapped` et `mapped_column`. L'acceptation de `NULL` découle du type : `Mapped[str]` donne une colonne `NOT NULL`, `Mapped[str | None]` une colonne qui accepte `NULL`. Seule la description est facultative.

### `app/schemas/`

| Nom | Défini dans | Utilisé dans | Pourquoi il existe |
|---|---|---|---|
| `Etat` | `tache.py` | champ `etat` de tous les schémas | Les codes `"a_faire"`, `"en_cours"`, `"terminee"`, écrits une seule fois. Le front les traduit en libellés (« À faire »…). |
| `TacheCreation` | `tache.py` | `app/crud/tache.py` (type de `nouvelle_tache`), `app/api/taches.py` (route POST) | Vérifie le JSON reçu pour créer une tâche : `titre`, `description` (facultative), `etat`, `date_echeance`. Les dates de création et de modification n'y figurent pas : c'est `crud` qui les écrit. `extra="forbid"` : tout champ inconnu est refusé (`422`, type `extra_forbidden`), qu'il s'agisse d'une date envoyée par le client ou d'une faute de nom (`Description`) ; sans ça, la donnée serait perdue sans aucune erreur. |
| `TacheMiseAJour` | `tache.py` | `app/crud/tache.py` (type de `tache_modifiee`), `app/api/taches.py` (route PUT) | Vérifie le JSON reçu pour modifier une tâche : les mêmes champs. `date_maj` est écrite par `crud`, `date_creation` ne change jamais. Comme pour la création, un champ inconnu est refusé (`extra="forbid"`). |
| `TacheLecture` | `tache.py` | `response_model` de chaque route de `app/api/taches.py` | Décrit exactement le JSON renvoyé : `id`, `titre`, `description`, `etat`, `date_echeance`, `date_creation`, `date_maj`, ni plus ni moins. `model_config = ConfigDict(from_attributes=True)` : Pydantic lit les attributs de l'objet SQLAlchemy `Tache` que renvoie `crud`. Les horodatages sortent au format `2026-11-16T00:00:00Z`. |
| schéma de modification partielle | à créer | route PATCH | ⏳ Les mêmes champs que `TacheMiseAJour`, tous facultatifs mais jamais nuls (sauf `description`) ; `crud` ne modifie que ceux qui ont été envoyés. Voir les deux pièges ci-dessous. |

✅ **Description facultative (décidé par Nadia).** Dans les schémas d'entrée, `description: str | None = Field(default=None, min_length=1)` : `null` est accepté, la chaîne vide `""` est refusée (`422`). Une tâche sans description est donc toujours enregistrée `NULL`, jamais `""`. Le front envoie `null` quand le champ est vide. En base, la colonne est restée nullable dans la migration `0ee3d06440b5`, qui a passé les autres colonnes en `NOT NULL`.

**⏳ Deux pièges du schéma de modification partielle** (vérifiés avec Pydantic 2.14.3 et Python 3.12.3) :

1. **« Facultatif » ne veut pas dire « peut valoir `null` ».** Avec `titre: str | None = None`, le JSON `{"titre": null}` est accepté et `model_dump(exclude_unset=True)` renvoie `{'titre': None}` : `crud` effacerait le titre. Les champs qui ne doivent jamais être nuls gardent donc leur vrai type, avec une valeur par défaut :

   ```python
   titre: str = Field(default=None, min_length=1)
   description: str | None = Field(default=None, min_length=1)   # seule exception : peut valoir null
   etat: Etat = None
   date_echeance: date = None
   ```

   Pydantic ne vérifie pas la valeur par défaut (un champ absent ne provoque pas d'erreur), mais il vérifie toute valeur envoyée : `{"titre": null}`, `{"etat": null}` et `{"date_echeance": null}` reçoivent une réponse `422` (types `string_type`, `enum`, `date_type`). `crud` applique ensuite `model_dump(exclude_unset=True)` : les champs envoyés, et seulement eux.
2. **Garder `.value` pour `etat`, y compris dans PATCH.** `model_dump()` renvoie le membre de l'énumération (`Etat.TERMINEE`), pas son texte. En Python 3.12, `str(Etat.TERMINEE)` donne `'Etat.TERMINEE'` ; seul `Etat.TERMINEE.value` donne `'terminee'`. `crud` remplace donc `etat` par sa `.value` avant d'écrire, comme le font déjà `creer_tache` et `modifier_tache`.

### `app/crud/tache.py`

| Fonction | Appelée par | Ce qu'elle fait | État |
|---|---|---|---|
| `creer_tache(nouvelle_tache, db)` | route `creer_tache` | Copie `nouvelle_tache` dans un objet `Tache`, `add`, `commit`, `refresh` (pour récupérer l'`id`), renvoie la tâche. En cas d'erreur : journal ERROR avec la trace (`logger.exception`), `rollback`, puis `raise`. Écrit elle-même `date_creation` et `date_maj`, avec la même valeur `datetime.now(timezone.utc)`. | ✅ |
| `lister_taches(db)` | route `lister_taches` | `db.scalars(select(Tache).order_by(Tache.id)).all()`, au style SQLAlchemy 2 : toutes les lignes, triées par `id` (sans tri, PostgreSQL ne garantit aucun ordre). Lecture seule : ni `commit`, ni `refresh`, ni `rollback`. ⏳ Recevra les filtres `terminee`, `date_echeance_min`, `date_echeance_max` et triera par `date_echeance` puis `id`. | ✅ |
| `lire_tache(tache_id, db)` | route `lire_tache` | `db.get(Tache, tache_id)` : renvoie la tâche, ou `None` si elle n'existe pas. C'est la route qui transforme ce `None` en réponse `404` : `crud` ne connaît pas HTTP. | ✅ |
| `modifier_tache(tache_id, tache_modifiee, db)` | route `modifier_tache` | Retrouve la ligne existante avec `db.get(Tache, tache_id)` (renvoie `None` si elle n'existe pas, et la route répond `404`), remplace ses valeurs par celles de `tache_modifiee` (sans toucher `date_creation`), puis `commit` : SQLAlchemy envoie un `UPDATE`. Pas de `add` : l'objet vient déjà de la base. En cas d'erreur : journal ERROR avec la trace, `rollback`, puis `raise`. Écrit elle-même `date_maj`, avec `datetime.now(timezone.utc)`. | ✅ |
| `supprimer_tache(tache_id, db)` | route `supprimer_tache` | `db.get` pour retrouver la tâche (`None` si elle n'existe pas), `db.delete` la met en attente de suppression, `commit` envoie le `DELETE`. Sans `commit`, rien ne serait supprimé alors que l'API répondrait 200. En cas d'erreur : journal ERROR avec la trace, `rollback`, puis `raise`. | ✅ |
| à nommer (`tache_id`, modifications, `db`) | route PATCH | `db.get` (`None` : la route répond `404`) ; `donnees = modifications.model_dump(exclude_unset=True)` ; si `etat` est présent, il est remplacé par sa `.value` ; chaque champ reçu est appliqué à la tâche ; `date_maj = datetime.now(timezone.utc)` ; `commit`, `refresh`. En cas d'erreur : `rollback` puis `raise`. | ⏳ |

### `app/main.py` : le point de départ

| Nom | Appelé par | Pourquoi il existe |
|---|---|---|
| `app` | **uvicorn** (`uvicorn app.main:app`), les tests (`TestClient(app)`) | L'application FastAPI. `main.py` ne fait que l'assembler : il la crée, puis branche les routeurs avec `app.include_router(...)`. Sa `DESCRIPTION` (affichée en haut de `/docs`) est écrite sans indentation : en Markdown, une ligne qui commence par 4 espaces ou plus s'affiche comme du code. |

### `app/api/` : les routes

| Nom | Défini dans | Appelé par | Pourquoi il existe |
|---|---|---|---|
| `router` | `accueil.py`, `taches.py` | `app/main.py` (`include_router`) | Un `APIRouter` regroupe les routes d'une ressource. Celui de `taches.py` a le préfixe `/taches` : `@router.get("/{tache_id}")` répond donc sur `/taches/{tache_id}`. Son étiquette (`tags`) regroupe ses routes dans `/docs`. |
| `accueil` | `accueil.py` | **FastAPI**, sur `GET /` | Vérifie que l'API répond. |
| `lister_taches`, `lire_tache`, `creer_tache`, `modifier_tache`, `supprimer_tache` | `taches.py` | **FastAPI**, quand une requête arrive sur leur URL | Reçoivent la requête, appellent la fonction de `crud`, transforment un `None` en `404`, renvoient la réponse. |

### Trois pièges de lecture

1. **Les routes et `get_db` ne sont appelées nulle part dans le code.** C'est FastAPI qui les appelle quand une requête arrive.
2. **`app/api/taches.py` et `app/crud/tache.py` ont des fonctions de même nom** (`creer_tache`, `lire_tache`…). Ce sont deux fonctions différentes. `app/api/taches.py` fait `from app import crud` et appelle `crud.tache.creer_tache(...)` avec le nom complet ; c'est `app/crud/__init__.py` qui rend `crud.tache` disponible. Avec `from app.crud.tache import creer_tache`, la route `def creer_tache` remplacerait la fonction importée, et la route s'appellerait elle-même.
3. **Deux mondes portent le nom « tâche ».** `TacheCreation` / `TacheMiseAJour` (Pydantic) décrivent le JSON qui **entre** dans l'API, et `TacheLecture` celui qui en **sort**. `Tache` (SQLAlchemy) décrit une **ligne de la table**. `crud` passe de l'un à l'autre : `Tache(titre=nouvelle_tache.titre, ...)`. C'est pour ça que les noms sont identiques partout : `date_echeance` est le nom de la colonne, de l'attribut Python et du champ JSON.

---

## 6. Le trajet d'une requête : créer une tâche

```
Front : POST /taches/  {"titre": "Courses", "description": "lait", "etat": "a_faire", "date_echeance": "2026-11-20"}
 → FastAPI vérifie le JSON avec TacheCreation            app/schemas/tache.py   (sinon : erreur 422)
 → FastAPI appelle get_db() → SessionLocal()             app/db/database.py
 → FastAPI appelle la route creer_tache(nouvelle_tache, db)   app/api/taches.py
     → crud.tache.creer_tache(nouvelle_tache, db)             app/crud/tache.py
         → Tache(...), dates du serveur en UTC, puis add, commit, refresh   app/models/tache.py + SQLAlchemy
         → INSERT INTO tache ... → PostgreSQL (Docker)   via psycopg2, db:5432
     ← la tâche, avec l'id créé par PostgreSQL
 ← FastAPI la renvoie au front en JSON, filtrée par TacheLecture (response_model)
 → get_db() reprend après yield → db.close()
```

---

## 7. Dates, heures et fuseaux horaires

✅ Règles appliquées depuis la migration `0ee3d06440b5`, pour que l'API fonctionne pour un utilisateur à Paris, à Montréal ou à Tokyo, changements d'heure compris.

L'API manipule **deux sortes de dates**, qui ne se traitent pas de la même façon :

| Champ | Ce qu'il représente | Python | PostgreSQL | JSON | Écrit par |
|---|---|---|---|---|---|
| `date_echeance` | un jour du calendrier de l'utilisateur (« à faire le 20 novembre ») | `date` | `date` | `"2026-11-20"` | l'utilisateur |
| `date_creation`, `date_maj` | un instant précis (« créée à ce moment-là ») | `datetime` avec fuseau UTC | `timestamp with time zone` | `"2026-11-16T00:00:00Z"` (`Z` est l'écriture courte de `+00:00` ; jamais une heure sans fuseau) | le serveur (`crud`) |

1. **Les instants sont enregistrés en UTC.** UTC n'a ni heure d'été ni heure d'hiver : une heure UTC désigne un seul instant, sans ambiguïté. `crud` utilise `datetime.now(timezone.utc)`, jamais `datetime.now()` (heure de la machine, qui dépend de son réglage) ni `datetime.utcnow()` (heure sans fuseau, déclarée obsolète depuis Python 3.12). Chaque connexion de l'application est réglée sur UTC (`connect_args` dans `app/db/database.py`) : les horodatages arrivent toujours avec le décalage `+00:00`, quel que soit le réglage du serveur PostgreSQL.
2. **La conversion à l'heure locale se fait uniquement à l'affichage, dans le navigateur.** Le navigateur connaît le fuseau de l'appareil et ses règles de changement d'heure. `Intl.DateTimeFormat` s'en sert : la même valeur `2026-11-18T21:30:00Z` s'affiche 22:30 à Paris (UTC+1 en hiver), 16:30 à Montréal (UTC−5), et 06:30 le 19 novembre à Tokyo (UTC+9). Le serveur ne fait jamais ce calcul : il n'a pas besoin de connaître les fuseaux, et ne peut donc pas se tromper de règle.
3. **`date_echeance` n'a pas de fuseau.** Le 20 novembre est le 20 novembre partout. La transformer en instant (minuit UTC) la ferait afficher le 19 sur le continent américain.
4. **« Aujourd'hui » est fourni par le navigateur.** Pour les filtres et les compteurs, l'API reçoit la date du jour de l'utilisateur (`date_echeance_min`, `date_echeance_max`, `date_ref`) au lieu de la calculer : à 0 h 30 à Paris, un serveur réglé sur UTC est encore la veille.
5. **Aucune API externe.** Le fuseau de l'utilisateur vient de son navigateur ; le serveur n'en a pas besoin.

---

## 8. Configuration et secrets

Toutes les valeurs propres à une machine sont dans `.env`, à la racine du projet :

| Variable | Lue par | Rôle |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | `docker-compose.yml` (création de la base au premier démarrage) et `app/core/config.py` | Identifiants de la base |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `app/core/config.py`, et `docker-compose.yml` pour le port publié | Où joindre la base depuis la machine (`localhost`, `5433`). Dans le conteneur `api`, `docker-compose.yml` les remplace par `db` et `5432`. |

- `Settings` (dans `app/core/config.py`) lit les **variables d'environnement**, puis le **`.env`** de la racine. Une variable d'environnement l'emporte sur le `.env` : c'est ce qui permet à Compose de donner `POSTGRES_HOST=db` au conteneur `api`.
- S'il manque une variable, l'API, Alembic et les tests refusent de démarrer, avec un message qui nomme la variable sans afficher de valeur.
- Alembic n'a pas sa propre adresse : `env.py` crée sa connexion avec `settings.database_url`, sans passer par `alembic.ini`.
- `URL.create()` protège les caractères spéciaux du mot de passe : l'adresse fonctionne même avec `@`, `:`, `/` ou `%` (testé). Le mot de passe actuel, généré avec `openssl rand -hex 24`, n'en contient pas.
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
| `0ee3d06440b5_contrat_dates_utc_codes_etat_colonnes_` | Écrite à la main (autogenerate ne sait ni renommer une colonne, ni convertir des données). **1.** Vérifie que les lignes existantes n'ont ni titre, ni état, ni date vide, et que leurs états sont connus ; sinon elle s'arrête sans rien modifier. **2.** Renomme `dateEch`, `dateCre`, `dateMaj` en `date_echeance`, `date_creation`, `date_maj`, avec `op.alter_column(..., new_column_name=...)`, qui garde les données. **3.** Convertit `date_creation` et `date_maj` en `timestamp with time zone` : `postgresql_using="date_creation::timestamp AT TIME ZONE 'UTC'"` donne minuit UTC du jour enregistré. Sans `AT TIME ZONE 'UTC'`, PostgreSQL utiliserait le fuseau du serveur (un test le vérifie avec Auckland, UTC+13). **4.** Remplace les libellés d'état par les codes `a_faire`, `en_cours`, `terminee`. **5.** Passe `titre`, `etat` et les trois dates en `NOT NULL` ; `description` reste facultative. **6.** Ajoute la contrainte `ck_tache_etat`. `downgrade` fait exactement l'inverse. |
| `1a80f926e43c_suppression_index_en_double_sur_la_cle_` | Supprime l'index `ix_tache_id`, qui doublait celui de la clé primaire (`tache_pkey`) : PostgreSQL mettait à jour deux index à chaque écriture, pour rien. Aucune donnée n'est touchée ; `downgrade` recrée l'index. |

Une migration déjà appliquée ne se modifie plus : on en crée une nouvelle.

**Avant une migration qui modifie des données, une sauvegarde, hors du dépôt.** Avec le montage du code et `alembic upgrade head` au démarrage du conteneur, une nouvelle migration s'applique toute seule au prochain démarrage de l'API, même après un redémarrage du PC.

```bash
# depuis todo_fastapi/ : sauvegarder la base (format compressé de pg_dump)
docker compose exec -T db pg_dump -U apitacheuser -Fc apitache > ~/sauvegardes/apitache_AAAA-MM-JJ.dump
# restaurer en cas de problème (remplace le contenu de la base)
docker compose exec -T db pg_restore -U apitacheuser -d apitache --clean < ~/sauvegardes/apitache_AAAA-MM-JJ.dump
```

Les tests appliquent toutes les migrations à chaque lancement (`upgrade head`), vérifient qu'elles correspondent au modèle (`alembic check`), puis les défont (`downgrade base`). La migration `0ee3d06440b5` est aussi testée **avec des données** : une tâche enregistrée à l'ancienne révision est convertie (état, dates à minuit UTC), puis retrouve ses valeurs d'origine au `downgrade` ; une tâche sans titre empêche la migration, sans rien modifier. Pour cela, `alembic/env.py` accepte une connexion transmise par les tests (`config.attributes["connection"]`), et garde son comportement habituel en ligne de commande. Dans ce cas, il ne règle pas non plus les journaux (`fileConfig`) : il retirerait ceux de pytest et ceux de l'application. Dans `env.py`, l'import `from app.models.tache import Tache` paraît inutilisé, mais il est indispensable : sans lui, `--autogenerate` générerait une migration qui supprime la table.

---

## 10. Lancer le projet

### Avec Docker : la base et l'API en une commande

```bash
# depuis todo_fastapi/
cp .env.example .env          # puis remplir POSTGRES_PASSWORD
docker compose up -d --build  # construit l'image de l'API, lance la base puis l'API
docker compose ps             # db « (healthy) », api « Up »
docker compose logs api       # migrations Alembic, puis « Uvicorn running »
# puis ouvrir http://localhost:8000/docs
```

En développement, `docker-compose.override.yml` est lu automatiquement : le code de `backend/` est monté dans le conteneur et l'API se recharge à chaque modification. Pas besoin de `--build`, sauf si le `Dockerfile` ou `requirements.txt` change.

### Sans Docker pour l'API (venv)

Utile pour déboguer l'API pas à pas dans VS Code. Le conteneur `api` occupe le port 8000 : on l'arrête d'abord.

```bash
# depuis todo_fastapi/
docker compose stop api       # libère le port 8000 ; la base continue de tourner

# depuis todo_fastapi/backend/
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload     # puis ouvrir http://127.0.0.1:8000/docs
```

### Lire les journaux

```bash
# depuis todo_fastapi/
docker compose logs -f api    # les journaux de l'API en direct ; Ctrl+C pour sortir
```

Une erreur de base de données y apparaît ainsi, suivie de la trace complète :

```
2026-11-19 18:26:42,345 ERROR app.crud.tache : Échec de la création d'une tâche : transaction annulée
Traceback (most recent call last):
  File "/app/app/crud/tache.py", line 29, in creer_tache
```

### Lancer les tests

Les tests tournent dans le venv, sur le serveur PostgreSQL du conteneur `db`, qui doit tourner. À chaque lancement :

1. **Avant d'importer l'application**, `tests/conftest.py` règle la configuration sur la base `apitache_test` : le moteur de `app.db.database` vise lui-même la base de test, pas seulement `get_db`.
2. **Garde-fou** : la base visée par ce moteur, puis la base réellement connectée (`SELECT current_database()`), doivent finir par `_test` et différer de la base de l'application. Sinon, les tests s'arrêtent avant toute suppression ou écriture.
3. La base de test est **supprimée puis recréée** (`DROP DATABASE … WITH (FORCE)`, puis `CREATE`) : jamais d'état hérité d'un lancement interrompu.
4. Elle est **construite par les migrations** (`alembic upgrade head`), comme la vraie base, et non par le modèle. Une migration fausse fait donc échouer les tests.
5. `test_migrations.py` lance `alembic check` : il échoue si le modèle et les migrations divergent.
6. En fin de session, `alembic downgrade base` défait toutes les migrations, ce qui teste aussi les retours en arrière.

```bash
# depuis todo_fastapi/backend/, venv activé
pip install -r requirements-dev.txt   # une seule fois : pytest et httpx2
pytest                                # tous les tests : « 27 passed », sans avertissement
pytest -v                             # le détail, test par test
```

Le moindre avertissement fait échouer les tests (`filterwarnings = error` dans `pytest.ini`) : un avertissement non bloquant passe inaperçu.

### L'API dans Docker : quatre réglages

1. ✅ **L'adresse de la base change.** Depuis la machine, la base est sur `localhost:5433` (le port publié). Depuis le conteneur `api`, `localhost` désigne le conteneur `api` lui-même : la base y est joignable par son nom de service et son port **interne**, `db:5432`. Aujourd'hui, `POSTGRES_PORT=5433` sert à la fois au port publié et à l'adresse de connexion. Le service `api` reçoit donc ses variables **une par une** dans sa rubrique `environment` : `POSTGRES_USER`, `POSTGRES_PASSWORD` et `POSTGRES_DB` reprises du `.env`, et `POSTGRES_HOST=db`, `POSTGRES_PORT=5432` écrits en dur pour le réseau Docker. On n'utilise pas `env_file`, qui transmettrait **tout** le `.env` au conteneur.
2. ✅ **uvicorn écoute sur `0.0.0.0`** (`--host 0.0.0.0`). Dans un conteneur, un serveur qui n'écoute que sur `127.0.0.1` refuse les requêtes transmises par Docker, qui arrivent par la carte réseau du conteneur. Le port reste publié sur `127.0.0.1` de la machine dans `docker-compose.yml`.
3. ⏳ (étape 6) **En production, derrière nginx, `root_path="/api"`** (option `--root-path /api` d'uvicorn). nginx reçoit `/api/taches/`, retire le préfixe et transmet `/taches/` à `api:8000`. `root_path` indique à FastAPI son adresse publique, pour que la documentation `/api/docs` charge `/api/openapi.json`.
4. ⏳ (étapes 5 et 6) **Les clients appellent les chemins exacts** (`/taches/` avec la barre oblique finale, `/taches/4` sans). Sinon FastAPI répond par une redirection construite avec l'adresse qu'il voit, `http://api:8000/…`, que le navigateur ne peut pas joindre.

---

## 11. Bonnes pratiques appliquées

- **Une responsabilité par fichier** : assemblage (`app/main.py`), routes (`app/api/`), configuration (`app/core/`), accès aux données (`app/crud/`), structure des tables (`app/models/`), validation (`app/schemas/`), connexion (`app/db/`).
- **Validation à l'entrée** : tout ce qui arrive du front passe par un schéma Pydantic avant d'atteindre la base.
- **Aucun secret dans le code ni dans Git** : `.env` ignoré, `.env.example` publié.
- **Environnement reproductible** : versions figées dans `requirements.txt`, base lancée par `docker-compose.yml`.
- **Structure de la base versionnée** avec Alembic.
- **Sessions toujours fermées** (`get_db` avec `finally`) et **transactions annulées en cas d'erreur** (`rollback` puis `raise`, pour ne jamais masquer une erreur).

### ⏳ Prévues, avec leur raison

Validées le 2026-11-19. L'étape où chacune est faite figure dans la feuille de route (section 12).


- ✅ **Images Docker en version exacte** (`python:3.12.16-slim-trixie`, `postgres:17.12-trixie`), étape 3. Avec `postgres:17` tout court, un `docker compose pull` peut changer de version sans prévenir. La version exacte rend l'installation reproductible. `17.12` est la version qui tourne déjà : les données ne sont pas touchées.
- ✅ **L'API tourne sans droits d'administration dans son conteneur** (utilisateur dédié, pas `root`), étape 3. Une faille dans l'API ne donnerait pas le contrôle du conteneur.
- ✅ **Le conteneur `api` reçoit les variables `POSTGRES_*` une par une** (rubrique `environment`), et non tout le `.env` (`env_file`), étape 3. Chaque conteneur ne reçoit que ce dont il a besoin : une variable ajoutée au `.env` pour un autre usage n'arrive pas dans le conteneur.
- ✅ **Tests sur une base de test dédiée** (`apitache_test`), étape 4.1. Pendant les tests, aucun moteur de l'application ne vise `apitache` : la configuration est réglée sur `apitache_test` avant d'importer l'application, et un garde-fou vérifie la base réellement utilisée (nom en `_test`, différent de la base de l'application) avant toute écriture. La base de test est recréée à chaque lancement et construite par les migrations Alembic, pour qu'une migration fausse fasse échouer les tests. Un test qui crée et supprime des tâches ne doit jamais toucher les vraies données.
- ✅ **Code de l'API regroupé dans `app/`**, étape 4.2, en une seule fois, une fois les tests en place, avec `git mv` pour que Git garde l'historique de chaque fichier. Le code qui fait tourner l'API est séparé de l'outillage (`alembic/`, `tests/`, `requirements.txt`). Un seul nom de premier niveau (`from app.models.tache import Tache`) évite qu'un nom générique comme `db`, `models` ou `schemas` entre en conflit avec une bibliothèque installée. C'est aussi la disposition de la documentation de FastAPI.
- ✅ **`app/core/config.py` : configuration typée avec pydantic-settings**, étape 4.3. Une classe `Settings` déclare chaque variable avec son type : s'il en manque une, l'API refuse de démarrer avec un message qui la nomme, au lieu de planter plus tard sur une adresse de base contenant `None`. L'adresse est construite avec `sqlalchemy.engine.URL.create()`, qui protège les caractères spéciaux du mot de passe. Aujourd'hui, la f-string casse si le mot de passe contient `@` ou `/` : c'est pour ça qu'il a été généré en hexadécimal. Elle est définie une seule fois et réutilisée par Alembic.
- ✅ **Routes dans `app/api/taches.py`, avec un `APIRouter`**, étape 4.4. `app/main.py` ne fait plus qu'assembler : création de l'application, CORS, inclusion des routeurs. Il reste le point de départ, court et lisible. Chaque ressource a son fichier de routes : la future table `projet` aura le sien sans allonger `app/main.py`.
- ✅ **Types de retour sur toutes les fonctions** (par exemple `-> Tache | None` dans `crud`), étape 4.5. Pour les routes, le schéma de réponse est donné par `response_model`, et le type de retour indique l'objet SQLAlchemy renvoyé (`-> Tache`) : FastAPI refuse un modèle SQLAlchemy comme schéma de réponse (testé : `FastAPIError`), c'est donc `response_model` qui l'emporte. Le type documente ce que renvoie la fonction, et VS Code signale l'utilisation d'un résultat qui peut valoir `None` sans vérification. C'est exactement l'oubli qui ferait répondre `500` au lieu de `404`.
- ✅ **Journaux avec `logging`, jamais `print`**, étape 4.5, au minimum dans les `except` de `crud`, avant le `rollback`. Un journal porte un niveau (`ERROR`, `INFO`…), une date et l'endroit d'où il vient. `logger.exception` enregistre aussi la trace complète de l'erreur, et tout se relit avec `docker compose logs api`. Un `print` n'a rien de tout ça et ne se filtre pas.
- ✅ **Modèle réécrit en SQLAlchemy 2** (`DeclarativeBase`, `Mapped`, `mapped_column`), étape 4.6, dans la même migration que la conversion des dates et la description facultative (voir section 5).
- **Pas de couche `services/` au-dessus de `crud`** (décision). La todo n'a pas de règles métier : ce seraient des fonctions qui ne font que transmettre l'appel à `crud`. Cette couche se justifiera quand il y aura des règles métier, comme un panier ou un stock.

---

## 12. Feuille de route

C'est la feuille de route **complète** du projet, front compris. [FRONTEND.md](FRONTEND.md) y renvoie : elle n'est écrite qu'ici, pour qu'une case ne soit jamais cochée dans un document et oubliée dans l'autre.

Deux règles valent pour toutes les étapes :

- **chaque sous-étape se termine par un commit**, qui contient aussi la mise à jour de la documentation concernée ;
- **chaque étape se termine par un envoi sur GitHub** (`git push`).

### Fait

- [x] Routes FastAPI et schémas Pydantic ; modèle SQLAlchemy et migration Alembic ; PostgreSQL dans Docker, configuration par `.env`
- [x] CRUD complet branché sur `crud` : POST (`201`), GET liste triée par `id`, GET par `id`, PUT et DELETE (`404` si la tâche n'existe pas)
- [x] **Étape 1** : cahier des charges du front validé ([FRONTEND.md](FRONTEND.md)), avec les décisions « tâche décochée → A faire » et « description facultative » ; l'ancien front n'est plus décrit dans ce document
- [x] **Étape 2** : historique réécrit (ancien front retiré de tous les commits, auteur corrigé avec l'adresse « noreply » GitHub) ; dépôt privé sur GitHub et premier envoi
- [x] **Étape 3** : la base et l'API tournent dans Docker (`docker compose up -d`), avec un mode développement qui recharge le code automatiquement

### Étape 3 — L'API dans Docker

**Produit :** `docker compose up` lance la base et l'API ; l'API conteneurisée lit les tâches existantes et répond sur `http://localhost:8000/docs`.

- [x] **3.1** `backend/.dockerignore` et `backend/Dockerfile` : image `python:3.12.16-slim-trixie`, utilisateur sans droits d'administration, `requirements.txt` installé avant le code, démarrage par `alembic upgrade head` puis uvicorn sur `0.0.0.0`. Image construite et vérifiée seule. → commit « Docker : image de l'API »
- [x] **3.2** `docker-compose.yml` : `postgres:17.12-trixie` avec `healthcheck` (`pg_isready`) ; service `api` (variables `POSTGRES_*` une par une, `POSTGRES_HOST=db`, `POSTGRES_PORT=5432`, démarrage après la base en bonne santé, port `127.0.0.1:8000`). → commit « Docker Compose : service api, base vérifiée au démarrage »
- [x] **3.3** `docker-compose.override.yml` : mode développement (code de `backend/` monté dans le conteneur, `--reload`). → commit « Docker Compose : mode développement »
- [x] **3.4** Vérification complète : données existantes lues par l'API, migration appliquée au démarrage, rechargement automatique. → envoi

### Étape 4 — Le contrat de l'API, avant le front

**Produit :** une API testée automatiquement, rangée dans `app/`, configurée par une classe typée, avec un contrat de données définitif (dates UTC, description facultative, réponses décrites par `response_model`).

- [x] **4.1** Tests pytest sur une **base de test dédiée** (`apitache_test`), recréée à chaque lancement et construite par les migrations (`upgrade head`, puis `downgrade base` en fin de session) ; garde-fou sur la base réellement utilisée par le moteur de l'application et par Alembic ; test `alembic check` ; avertissements bloquants ; `requirements-dev.txt` figé (pytest, httpx2). → commits « Tests : pytest sur une base de test dédiée » et « Tests : base construite par les migrations, avertissements bloquants »
- [x] **4.2** Regroupement dans `app/`, **en une seule fois** : `git mv`, imports, `alembic/env.py`, commande uvicorn du `Dockerfile`, documentation. Tests au vert avant et après. → commit « Structure : code de l'API regroupé dans app/ »
- [x] **4.3** `app/core/config.py` : classe `Settings` (pydantic-settings), refus de démarrer s'il manque une variable, adresse construite avec `URL.create()`, réutilisée par Alembic. → commit « Configuration : Settings et URL.create() »
- [x] **4.4** `app/api/taches.py` : routes dans un `APIRouter` ; `app/main.py` ne fait plus qu'assembler. → commit « Routes : APIRouter »
- [x] **4.5** Types de retour (les routes de tâches à la 4.7, avec `response_model`) ; journaux configurés une fois au démarrage (`app/core/journaux.py`), un `logger` par module, `logger.exception` avant le `rollback` ; valeurs SQL cachées (`hide_parameters`) ; fonctions renommées en snake_case (`lister_taches`, `lire_tache`, `creer_tache`, `modifier_tache`, `supprimer_tache`, `accueil`) ; test d'une panne de base simulée. → commit « Qualité : types de retour et journaux »
- [x] **4.6** Contrat des données, **une seule migration Alembic** (`0ee3d06440b5`, écrite à la main) : modèle réécrit en SQLAlchemy 2 ; colonnes en snake_case (`date_echeance`, `date_creation`, `date_maj`, aussi dans le code et le JSON) ; `date_creation` et `date_maj` en `timestamp with time zone`, écrites par `crud` en UTC et retirées des schémas d'entrée ; état en codes stables (`a_faire`, `en_cours`, `terminee`) avec contrainte CHECK ; description facultative ; autres colonnes en `NOT NULL` ; tests de la migration avec données. Sauvegarde `pg_dump` faite avant. → commit « Contrat : dates UTC, description facultative, modèle SQLAlchemy 2 »
- [x] **4.7** `Etat`, `TacheCreation`, `TacheMiseAJour` et `TacheLecture` dans `app/schemas/tache.py` ; `response_model` sur chaque route, `404` documenté ; tests de la forme exacte des réponses et du contrat OpenAPI. → commit « Schémas : Etat unique, response_model » → envoi
- [x] **Finitions** : champs inconnus refusés (`extra="forbid"`) ; description de `/docs` sans indentation ; `lister_taches` au style SQLAlchemy 2 (`select`) ; index en double sur la clé primaire retiré (migration `1a80f926e43c`). → commit « Finitions de l'étape 4 »

### Étape 5 — Le front React

**Décidé avant de commencer :** l'application s'appelle « Hype Motiv » (nom technique `hype-motiv`), sans logo dessiné (le nom en texte sert de logo), avec la police Inter. Le dossier `todo_fastapi` et le dépôt ne sont **pas** renommés maintenant : voir « Plus tard ».

**Produit :** l'application complète en développement : accueil, page Tâches avec ses quatre vues et leurs compteurs, ajout, modification, case à cocher, suppression, thèmes jour et nuit, responsive et accessible. Les routes de l'API arrivent au moment où le front en a besoin, chacune avec ses tests.

- [x] **5.1** Projet Vite et React Router, versions fixées, ESLint sans erreur, modèle de départ nettoyé, icône d'onglet « H » à la place de celle de Vite ; `.env`, `.env.example`, `.env.production`. → commit « Front : projet Vite et React Router »
- [x] **Passage à TypeScript** (avant la 5.2) : fichiers renommés en `.ts` et `.tsx` ; `tsconfig.json` avec une configuration pour le navigateur et une pour Node ; règles strictes ; `VITE_API_URL` typée ; ESLint avec `typescript-eslint` ; `npm run build` lance `tsc -b` avant Vite. → commit « Front : passage à TypeScript »
- [ ] **5.2** Charte et thèmes jour/nuit :
  - [x] Tailwind CSS avec son plugin Vite, `theme.css` (deux thèmes exposés avec `@theme inline`), police Inter installée par npm (Fontsource, version variable fixée), `global.css`, script de thème dans `index.html`. → commit « Front : configuration de Tailwind et de la charte »
  - [ ] `useTheme`, `BoutonTheme`. → commit « Front : bascule jour/nuit »
- [ ] **5.3** Fondations : `utils/dates.ts`, `constants/` (états, vues), `services/api.ts` et `services/erreurs.ts`. → commit « Front : dates, constantes et accès à l'API »
- [ ] **5.4** Navbar, Hero, page d'accueil, routes, page introuvable, titre de l'onglet. → commit « Front : accueil, navigation et routes »
- [ ] **5.5** API : CORS (origines lues par `Settings`), filtres (`terminee`, `date_echeance_min`, `date_echeance_max`, tri par `date_echeance` puis `id`), `GET /taches/compteurs` déclarée avant `/taches/{tache_id}`, avec leurs tests. Front : `useTaches`, page Tâches, `Sidebar` avec compteurs, `ListeTaches`, `LigneTache` (chargement, liste vide, erreurs). → commits « API : CORS, filtres et compteurs » puis « Front : page Tâches et vues »
- [ ] **5.6** API : `PATCH /taches/{tache_id}` (champs non nuls, `exclude_unset`, `.value` pour `etat`), avec ses tests. Front : case à cocher avec mise à jour optimiste. → commits « API : modification partielle (PATCH) » puis « Front : case à cocher »
- [ ] **5.7** Tâches urgentes. API : migration qui ajoute une colonne `urgente` (booléen, `NOT NULL`, `server_default` false) ; `urgente` facultatif dans `TacheCreation` (false par défaut), **obligatoire** dans `TacheMiseAJour` (le PUT remplace toute la tâche : un défaut à false retirerait l'urgence en silence), présent dans `TacheLecture` et dans le PATCH ; filtre `?urgente=true` sur `GET /taches/` (tâches non terminées, triées par `date_echeance` puis `id`) ; nombre d'urgentes dans `GET /taches/compteurs` ; tests pour chaque point. Front : drapeau sur chaque ligne (bouton avec `aria-pressed`), repère avec une icône **et** le mot « Urgent » (pas la couleur seule), bouton « Tâches urgentes (N) » au-dessus de la liste, vue `/taches/urgentes`. → commits « API : tâches urgentes » puis « Front : tâches urgentes »
- [ ] **5.8** `Dialogue`, `FormulaireTache` (ajout, modification, validation, `422` traduits, dates de création et de modification à l'heure locale), suppression avec confirmation. → commit « Front : formulaire et suppression »
- [ ] **5.9** Panneau des vues sur téléphone ; contrôle d'accessibilité (clavier, Lighthouse, dans les deux thèmes). → commit « Front : responsive et accessibilité » → envoi

### Étape 6 — Le front dans Docker

**Produit :** une seule commande lance toute l'application, en développement comme en production.

- [ ] **6.1** `frontend/.dockerignore` (exclut `.env` et `*.local`, mais pas `.env.production`) ; `frontend/Dockerfile` en deux cibles : dev (Vite sur `0.0.0.0`, `--strictPort`) et prod (`npm run build`, puis nginx en version fixée) ; `nginx.conf` (fichiers compilés, toute URL inconnue vers `index.html`, `/api/` relayé vers `api:8000` sans le préfixe). → commit « Docker : image du front et nginx »
- [ ] **6.2** Route `GET /sante`, qui vérifie la base (`SELECT 1`), et `healthcheck` du service `api` dans `docker-compose.yml` : nginx attend une API vraiment prête, pas seulement un conteneur démarré.
- [ ] **6.3** Compose : front de développement dans l'override (code monté, volume dédié à `node_modules`) ; `docker-compose.prod.yml` (nginx, uvicorn sans `--reload` avec `--root-path /api`, ports de l'API et de la base non publiés). → commit « Docker Compose : application complète, développement et production »
- [ ] **6.4** Vérification : une commande lance tout, en dev et en prod ; rechargement de `/taches/en-retard` ; documentation sur `/api/docs`. → envoi

### Étape 7 — Tests du front, README, publication

**Produit :** un dépôt prêt à être montré : front testé, README, installation vérifiée depuis zéro.

- [ ] **7.1** Tests du front : outil proposé et validé avant installation (Vitest et Testing Library) ; dates (UTC, passage à l'heure d'hiver), traduction des `422`, annulation des requêtes, composants principaux. → commit « Tests : front »
- [ ] **7.2** README : présentation, captures d'écran, pile technique, schéma d'assemblage, démarrage en une commande, tests, liens vers ces documents. → commit « Docs : README »
- [ ] **7.3** Vérification finale : clone neuf et `docker compose up` sur une machine propre, recherche de secrets dans tout l'historique, audit Lighthouse ; dépôt rendu public quand Nadia le décide. → envoi

### Plus tard

- [ ] Renommer le dossier `todo_fastapi` et le dépôt en `hype-motiv`, dans une étape à part. Compose tire le nom du projet du dossier, et le volume de la base s'appelle `todo_fastapi_todo_data` : un renommage sans précaution démarrerait sur un volume vide. Il faudra d'abord copier les données (sauvegarde `pg_dump` puis restauration, ou nom de projet fixé dans `docker-compose.yml`).
- [ ] Table `projet` liée à `tache` (clé étrangère), et une vue par projet dans le front
- [ ] « Annuler » juste après avoir coché une tâche
- [ ] Regroupement par jour dans la vue Prochainement
- [ ] En-têtes de sécurité dans nginx, dont la politique de sécurité du contenu (CSP)
- [ ] Intégration continue (GitHub Actions) : les tests lancés automatiquement à chaque envoi — outil à proposer et à valider
