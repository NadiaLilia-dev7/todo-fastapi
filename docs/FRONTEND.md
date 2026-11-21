# Front-end de l'application Todo

Ce document décrit l'interface React de l'application : ce que voit l'utilisateur, comment le code est organisé, **quel fichier fait quoi et qui l'appelle**, et comment le front s'assemble avec l'API et la base. Il est mis à jour à chaque étape, dans le même commit que le code.

Le backend (routes, base de données, configuration, migrations, gestion des dates) est décrit dans [ARCHITECTURE.md](ARCHITECTURE.md). Ce document ne le répète pas : il y renvoie.

Légende des états : ✅ fait et utilisé · ⏳ prévu, pas encore branché

> **Version actuelle : cahier des charges validé le 2026-11-18, après relecture.** Tout est encore ⏳. Chaque ligne passe en ✅ quand le code correspondant est écrit, testé et commité.

---

## 1. Objectif et utilisateurs

**Objectif.** Organiser ses tâches au quotidien : voir d'un coup d'œil ce qu'il faut faire aujourd'hui, ce qui arrive ensuite et ce qui est en retard, puis ajouter, modifier, terminer ou supprimer une tâche en quelques clics, sur ordinateur comme sur téléphone, de jour comme de nuit, **quel que soit le fuseau horaire de l'utilisateur**.

**Utilisateurs.** Une personne qui gère ses propres tâches. La première version n'a ni comptes ni partage : l'API n'a pas d'authentification, l'application est donc prévue pour tourner en local, pour un seul utilisateur. Elle ne doit pas être exposée sur Internet telle quelle.

**Ce que le projet montre.** Une application complète, de l'interface à la base : React, TypeScript et Tailwind CSS (Vite, React Router) pour l'interface, FastAPI pour l'API, PostgreSQL pour les données, et Docker Compose pour lancer l'ensemble en une commande.

**Identité.** La disposition de la page Tâches s'inspire des applications de gestion de tâches du marché (barre latérale de vues, liste, case à cocher). Le nom et les couleurs sont propres au projet. L'application s'appelle **« Hype Motiv »** (nom technique : `hype-motiv`). Il n'y a pas de logo dessiné : le nom, écrit dans la police de l'application, sert de logo dans la Navbar. L'icône de l'onglet est un « H ».

---

## 2. Fonctionnalités et écrans

### 2.1 Page d'accueil — `/`

- La **Navbar**, présente sur toutes les pages : le nom « Hype Motiv », qui sert de logo, liens « Accueil » et « Mes tâches », bouton de thème jour / nuit.
- Le **Hero** : le nom « Hype Motiv », une phrase qui dit à quoi elle sert, et un bouton « Voir mes tâches » qui mène à `/taches/aujourdhui`.
- Une **présentation** en trois blocs courts : les quatre vues, l'usage sur téléphone, le mode jour / nuit.

### 2.2 Page Tâches — `/taches/:vue`

La page est composée d'une **barre latérale** (les vues) et d'une **liste** (les tâches de la vue choisie). `/taches` redirige vers `/taches/aujourdhui`.

**Les quatre vues.** `J` désigne la date du jour **de l'utilisateur**, calculée par le navigateur à l'heure locale (voir section 2.6). Chaque vue se traduit par une requête précise à l'API.

| Vue | URL | Tâches affichées | Requête envoyée à l'API | Tri |
|---|---|---|---|---|
| Aujourd'hui | `/taches/aujourdhui` | non terminées, échéance = `J` | `GET /taches/?terminee=false&date_echeance_min=J&date_echeance_max=J` | échéance, puis `id` |
| Prochainement | `/taches/prochainement` | non terminées, échéance après `J` | `GET /taches/?terminee=false&date_echeance_min=J+1` | échéance, puis `id` |
| En retard | `/taches/en-retard` | non terminées, échéance avant `J` | `GET /taches/?terminee=false&date_echeance_max=J-1` | échéance, puis `id` |
| Terminées | `/taches/terminees` | état « Terminée », quelle que soit l'échéance | `GET /taches/?terminee=true` | échéance, puis `id` |

Chaque tâche apparaît dans une seule vue. Chaque vue affiche son **compteur** dans la barre latérale (une seule requête : `GET /taches/compteurs?date_ref=J`).

**Une ligne de tâche** contient : une case à cocher, le titre, la description (si la tâche en a une), la date d'échéance (format français, par exemple « 20 nov. 2026 »), l'état « En cours » s'il y a lieu, et deux boutons « Modifier » et « Supprimer ».

**Les actions :**

- **Ajouter une tâche** : bouton dans la barre latérale (et dans le message de liste vide). Ouvre le formulaire dans une fenêtre de dialogue. Date proposée par défaut : aujourd'hui (demain dans la vue Prochainement).
- **Terminer une tâche** : cocher la case. La tâche quitte la vue tout de suite, les compteurs se mettent à jour.
- **Décocher une tâche terminée** (vue Terminées) : elle repasse à l'état « A faire » (`PATCH` avec `{"etat": "a_faire"}`) et quitte la vue Terminées pour la vue qui correspond à son échéance.
- **Modifier une tâche** : ouvre le même formulaire, prérempli. Si l'échéance ou l'état change, la tâche peut changer de vue.
- **Supprimer une tâche** : demande une confirmation (« Supprimer « Courses » ? Cette action est définitive. »). Le bouton « Annuler » a le focus par défaut, pour qu'un appui sur Entrée ne supprime rien par accident.

**Le formulaire** contient quatre champs, chacun avec une étiquette visible : Titre (obligatoire), Description (facultative), État (obligatoire ; liste : À faire, En cours, Terminée) et Date d'échéance (obligatoire ; sélecteur de date). Ce sont les **seules** données envoyées à l'API : les dates de création et de modification sont écrites par le serveur. Une description laissée vide est envoyée comme `null`, jamais comme `""`. Les règles de validation sont les mêmes que celles de l'API (`TacheCreation`, `TacheMiseAJour`) : elles sont vérifiées dans le navigateur avant l'envoi, puis par l'API. Pendant l'envoi, le bouton « Enregistrer » est désactivé et affiche « Enregistrement… ». En modification, le formulaire affiche aussi, en lecture seule, « Créée le 18 nov. 2026 à 22:30 · Modifiée le … », à l'heure locale.

### 2.3 Responsive

- **Ordinateur (à partir de 768 px de large)** : la barre latérale est fixe à gauche, la liste occupe le reste.
- **Téléphone (moins de 768 px)** : la barre latérale est cachée. Un bouton « Vues », en haut de la page Tâches, l'ouvre par-dessus le contenu. Elle se ferme quand on choisit une vue, avec la touche Échap, en touchant le fond assombri ou avec le bouton « Fermer ».
- Le détail (tailles, accessibilité du menu) est en section 7.5.

### 2.4 Mode jour / nuit

- Un bouton dans la Navbar bascule entre le thème **nuit** (la palette d'origine de la maquette Figma) et le thème **jour**.
- Au premier passage, l'application suit le réglage du système (Windows, Android, macOS…).
- Le choix de l'utilisateur est mémorisé dans le navigateur et appliqué dès l'affichage de la page, sans clignotement du mauvais thème.
- Fonctionnement détaillé et couleurs : section 7.

### 2.5 Page introuvable — toute autre URL

Une URL inconnue (ou une vue qui n'existe pas, par exemple `/taches/demain`) affiche « Page introuvable » et un lien vers l'accueil.

### 2.6 Dates et fuseaux horaires

L'application fonctionne de la même façon à Paris, à Montréal ou à Tokyo, changements d'heure compris. Les règles complètes sont dans [ARCHITECTURE.md](ARCHITECTURE.md), section 7 ; voici ce que voit l'utilisateur :

- **L'échéance est un jour du calendrier** (« à faire le 20 novembre ») : elle s'affiche à l'identique partout.
- **Les dates de création et de modification sont des instants**, enregistrés en UTC par le serveur, et affichés à l'heure locale de l'appareil. Le même instant s'affiche « 22:30 » à Paris en hiver, « 23:30 » en été, « 16:30 » à Montréal.
- **« Aujourd'hui », « Prochainement » et « En retard » suivent le jour de l'appareil** de l'utilisateur. Une personne qui voyage voit les vues de son nouveau fuseau.
- **Aucun service extérieur** n'est appelé : c'est le navigateur qui connaît le fuseau de l'utilisateur et ses règles de changement d'heure.

---

## 3. Décisions prises, avec leur raison

| Décision | Pourquoi | Ce qui se passerait sans |
|---|---|---|
| **Vite** pour créer et compiler le projet | Serveur de développement qui démarre instantanément et recharge la page à chaque modification ; `npm run build` produit des fichiers statiques optimisés (`dist/`), servis en production par nginx. | Create React App, l'ancien outil, n'est plus maintenu par l'équipe React depuis 2025. |
| **React Router**, une URL par écran | Le bouton Retour, les favoris et le rechargement de la page fonctionnent comme sur un site classique. | Une seule URL pour tout : F5 ramène à l'accueil, impossible d'envoyer le lien d'une vue. |
| **La vue dans l'URL** (`/taches/en-retard`) plutôt que dans un `useState` | La vue affichée est une information que l'utilisateur doit pouvoir retrouver, mettre en favori ou partager. | Après un rechargement, on revient toujours sur Aujourd'hui. |
| **Tailwind CSS 4** avec son plugin Vite, sans `tailwind.config.js` ni PostCSS | Les styles sont écrits dans le JSX avec des classes : un composant tient en un seul fichier, et le style d'un composant ne peut pas casser celui d'un autre. Seules les classes utilisées partent dans le site. | Un fichier CSS par composant à garder synchronisé avec son JSX, et des noms de classes à inventer. |
| **Variables CSS nommées par leur rôle** (`--couleur-texte`, pas `--bleu`), dans un seul fichier (`theme.css`) | Changer de thème revient à redéfinir les valeurs ; les composants n'ont pas à savoir quel thème est actif. | Les couleurs seraient recopiées dans chaque fichier et le thème jour demanderait de modifier tous les composants. |
| **Variables exposées avec `@theme inline`, palette par défaut retirée** (`--color-*: initial`) | Une classe comme `bg-surface` lit `var(--couleur-surface)` et change de thème toute seule, sans `dark:`. Seules les couleurs de la charte existent. | Des classes `dark:` sur chaque élément, et des couleurs hors charte comme `bg-blue-500` acceptées sans erreur. |
| **`services/api.ts`**, le seul fichier qui parle au serveur | Même rôle que `app/crud/` côté Python : l'adresse de l'API, l'envoi du JSON et la traduction des erreurs sont écrits une seule fois. | Des `fetch` dans chaque composant, une gestion d'erreurs recopiée (et oubliée par endroits), et une route renommée qu'il faut chercher partout. |
| **L'adresse de l'API dans les fichiers d'environnement** (`VITE_API_URL`) | L'adresse change entre le développement (`http://localhost:8000`) et la production (`/api`). Détail en section 8. | Il faudrait modifier le code pour chaque environnement. |
| **Un hook `useTaches`** qui regroupe la logique des tâches | Le chargement, les erreurs et les mises à jour de la liste et des compteurs sont au même endroit, hors de l'affichage. La page `Taches.tsx` reste courte et lisible. | `Taches.tsx` mélangerait affichage, appels à l'API et gestion d'erreurs sur des centaines de lignes. |
| **Les composants reçoivent des données et des fonctions par leurs props** ; seule la page `Taches.tsx` (par `useTaches`) modifie les données | Il n'y a qu'un endroit où les données changent : pour comprendre un comportement, on sait où chercher. Les composants sont réutilisables et faciles à tester. | Chaque composant chargerait et modifierait ses propres données, avec des listes qui se contredisent. |
| **Instants en UTC, échéance sans fuseau, conversion à l'affichage** | Une heure UTC désigne un seul instant, sans heure d'été ni d'hiver ; seul le navigateur, qui connaît le fuseau de l'utilisateur, la convertit pour l'afficher. L'échéance est un jour du calendrier, identique partout. Règles complètes : ARCHITECTURE.md, section 7. | Des heures décalées d'une ou deux heures selon la saison ou le pays, et des échéances affichées la veille sur le continent américain. |
| **Dates de création et de modification écrites uniquement par le serveur** | Le front n'envoie que `titre`, `description`, `etat` et `date_echeance`. Le serveur est la seule horloge de référence, et personne ne peut envoyer une fausse date. | N'importe quel client pourrait envoyer `"date_creation": "2001-01-01"` et l'API l'enregistrerait. |
| **Filtrage par l'API, avec la date envoyée par le navigateur** (`date_echeance_min`, `date_echeance_max`, `date_ref`) | Le conteneur de l'API est réglé sur l'heure UTC. À 0 h 30 à Paris, il est encore 23 h 30 la veille en UTC : si le serveur décidait seul de la date du jour, la vue Aujourd'hui afficherait les tâches de la veille pendant une à deux heures. L'API reçoit donc des dates explicites, et c'est le navigateur qui sait quel jour on est pour l'utilisateur. | Des vues fausses autour de minuit ; ou bien tout télécharger pour filtrer dans le navigateur, ce qui ne tient plus quand il y a beaucoup de tâches. |
| **Filtre `terminee=true` ou `terminee=false`** plutôt qu'un paramètre `etat=` | Trois vues sur quatre demandent « tout sauf Terminée », ce qu'un paramètre `etat=` à une seule valeur ne sait pas exprimer. `terminee=false` dit exactement ce dont les vues ont besoin, et reste juste si un nouvel état est ajouté un jour. | Trois requêtes (une par état) à fusionner dans le navigateur, ou la liste des états non terminés recopiée dans le front. |
| **Une route de compteurs** (`GET /taches/compteurs?date_ref=…`) | Une seule requête, et c'est PostgreSQL qui compte (`COUNT`) au lieu de transférer toutes les tâches pour les compter. | Quatre requêtes de liste complètes à chaque modification, juste pour afficher quatre nombres. |
| **Case à cocher : mise à jour optimiste** | La tâche quitte la vue dès le clic, sans attendre le serveur. En cas d'erreur, elle est remise à sa place et un message l'explique. | Un délai visible à chaque clic ; l'utilisateur recoche en pensant que rien ne s'est passé. |
| **Une tâche décochée repasse à « A faire »** (décision de Nadia) | L'état qu'elle avait avant d'être terminée (par exemple « En Cours ») n'est enregistré nulle part. « A faire » est aussi ce qu'on attend en décochant. | Il faudrait enregistrer l'état précédent : une colonne et une migration de plus, pour un cas rare. |
| **Modification partielle (`PATCH`) : un champ absent n'est pas modifié, un `null` est refusé** | Le front n'envoie que les champs modifiés. Côté API, « facultatif » ne veut pas dire « peut valoir `null` » : un `null` explicite sur `titre`, `etat` ou `date_echeance` reçoit une réponse `422`. Seule `description` peut être mise à `null`, pour l'effacer. Détail dans ARCHITECTURE.md, section 5. | `{"titre": null}` effacerait le titre en base, et la tâche s'afficherait sans titre. |
| **Formulaires : on attend la réponse du serveur** | C'est le serveur qui crée l'`id` et qui peut refuser les données (`422`) ; le formulaire reste ouvert tant que l'enregistrement n'est pas confirmé. | Une tâche affichée qui n'existe pas en base, et une saisie perdue en cas d'erreur. |
| **Fenêtres de dialogue avec l'élément HTML `<dialog>`** | Le navigateur fournit le focus enfermé dans la fenêtre, la fermeture par Échap et le reste de la page inactif. Rien à installer. | Une bibliothèque de plus, ou une fenêtre faite à la main qui laisse le clavier sortir derrière. |
| **Annulation des requêtes dépassées** (`AbortController`), combinée au délai maximal de 10 s | Si on clique sur Aujourd'hui puis tout de suite sur En retard, la réponse lente d'Aujourd'hui est annulée. Une annulation voulue n'est jamais une erreur : seul le délai dépassé en est une. | Cette réponse arriverait en dernier et afficherait les tâches d'Aujourd'hui sous le titre « En retard » ; ou bien chaque changement de vue afficherait « Impossible de joindre le serveur ». |
| **Messages d'erreur écrits par le front, jamais ceux de l'API** | Les messages de validation de Pydantic sont en anglais et techniques (« String should have at least 1 character »). Le front les traduit à partir de leur code `type`, qui est stable, alors que le texte `msg` peut changer d'une version de Pydantic à l'autre. | Des messages en anglais à l'écran, et une traduction qui casse à la prochaine mise à jour. |
| **Codes stables dans l'API, libellés dans le front** (`"a_faire"` envoyé, « À faire » affiché) | L'API et la base n'échangent que des codes sans espace, sans majuscule ni accent (`a_faire`, `en_cours`, `terminee`) ; la base refuse toute autre valeur. Le front les traduit en français correct, sans toucher au contrat de l'API. | Des libellés en base (« A faire », « En Cours ») avec leurs incohérences, à recopier exactement dans chaque requête et chaque filtre. |
| **ESLint** avec `typescript-eslint` | Signale les variables inutilisées, les imports manquants et les oublis dans les dépendances de `useEffect`, et refuse `any` et `@ts-ignore`, avant même d'ouvrir le navigateur. | Ces erreurs ne se voient qu'à l'exécution, parfois longtemps après. |
| **En production, nginx sert le front et relaie `/api` vers l'API** | Le navigateur ne connaît qu'une seule adresse : pas de CORS en production, l'API n'a pas besoin d'être exposée directement, et le même build fonctionne quel que soit le serveur. | Il faudrait publier le port de l'API et figer son adresse dans le build. |
| **TypeScript en mode strict** (version 5.9.3) | Les fautes de nom, les types incorrects et les valeurs `null` oubliées sont signalés avant d'ouvrir le navigateur. `npm run build` lance `tsc -b` avant Vite, car Vite retire les types sans les vérifier. La version 7 n'est pas compatible avec `typescript-eslint` 8.73.0. | Une faute comme `tache.titer` ne se voit qu'à l'exécution, par un affichage vide. |
| **Pas de gestionnaire d'état** | À cette taille, `useState` et un hook suffisent. Tout outil supplémentaire sera proposé et justifié avant d'être ajouté. | — |
| **Description facultative** (décision de Nadia) | Obliger à écrire une description pour « Acheter du pain » freine la saisie. Le front envoie `null` quand le champ est vide ; l'API accepte `null` mais refuse la chaîne vide `""`, pour qu'une tâche sans description soit toujours enregistrée de la même façon (`NULL`). En base, la colonne reste nullable (`Mapped[str | None]`), dans la migration qui réécrit le modèle et passe les autres colonnes en `NOT NULL` (ARCHITECTURE.md, étape 4.6). | Le formulaire bloquerait tant que la description est vide ; ou bien la base mélangerait `""` et `NULL` pour dire la même chose, et chaque filtre devrait tester les deux. |

---

## 4. Cartographie du front

### 4.1 Arborescence

```
frontend/
├── .env                  VITE_API_URL pour le développement (jamais dans Git)
├── .env.example          modèle du .env, sans valeur sensible (dans Git)
├── .env.production       VITE_API_URL=/api, lu par npm run build (dans Git : aucune donnée sensible)
├── .gitignore            node_modules/, dist/, *.local (fourni par le modèle Vite ; .env est ignoré par le .gitignore de la racine)
├── .npmrc                save-exact=true : npm enregistre chaque version exacte, sans ^
├── .nvmrc                la version de Node du projet (24.15.0), lue par nvm
├── node_modules/         bibliothèques installées par npm install (jamais dans Git)
├── dist/                 le site compilé par npm run build (jamais dans Git)
├── index.html            la page unique ; contient le script qui applique le thème avant l'affichage
├── package.json          dépendances et scripts : dev, build (tsc -b puis vite build), lint, preview
├── package-lock.json     versions exactes installées (dans Git : même installation partout)
├── vite.config.ts        réglages de Vite : plugins React et Tailwind, port
├── tsconfig.json         point de départ de tsc -b : renvoie vers les deux fichiers suivants
├── tsconfig.app.json     règles TypeScript du code du navigateur (src/)
├── tsconfig.node.json    règles TypeScript de vite.config.ts (Node)
├── eslint.config.js      règles ESLint des fichiers .ts et .tsx, avec typescript-eslint
├── Dockerfile            ⏳ deux cibles : dev (serveur Vite) et prod (nginx)
├── .dockerignore         ⏳ exclut node_modules/, dist/, .env et *.local — mais PAS .env.production
├── nginx.conf            ⏳ prod : sert dist/ et relaie /api vers le service api
├── public/               fichiers copiés tels quels
│   └── favicon.svg       l'icône de l'onglet : un « H » jaune sur fond violet
└── src/
    ├── main.tsx          point d'entrée : démarre React, charge styles/global.css, active le routeur
    ├── App.tsx           UNIQUEMENT de l'assemblage : Navbar + routes
    ├── vite-env.d.ts     types de import.meta.env : déclare VITE_API_URL
    ├── assets/           images éventuelles (la police vient de npm, voir section 7.4)
    ├── styles/
    │   ├── theme.css     variables des deux thèmes, exposées à Tailwind avec @theme inline
    │   └── global.css    entrée CSS unique : imports, puis fond, texte et focus visible
    ├── services/
    │   ├── api.ts        TOUS les appels à l'API (équivalent de crud/ côté Python)
    │   └── erreurs.ts    ErreurApi et traduction des erreurs de l'API en messages français
    ├── hooks/
    │   ├── useTaches.ts  liste et compteurs d'une vue : chargement, erreurs, ajouter, modifier, cocher, supprimer
    │   └── useTheme.ts   thème actif, bascule, mémorisation
    ├── utils/
    │   └── dates.ts      dates à l'heure locale : aujourd'hui, décalage d'un jour, affichage en français
    ├── constants/
    │   ├── etats.ts      les trois valeurs exactes de l'API et leurs libellés affichés
    │   └── vues.ts       les quatre vues : URL, libellé, filtres envoyés à l'API, message si vide
    ├── components/       un composant = un rôle = un fichier
    │   ├── Navbar.tsx  BoutonTheme.tsx  Hero.tsx  Sidebar.tsx
    │   ├── ListeTaches.tsx  LigneTache.tsx  FormulaireTache.tsx  Dialogue.tsx
    └── pages/
        ├── Accueil.tsx           Hero + présentation
        ├── Taches.tsx            Sidebar + ListeTaches + dialogues
        └── PageIntrouvable.tsx   URL inconnue
```

**Ce qui a été ajouté à l'arborescence de départ, et pourquoi :**

- `hooks/` : pour sortir la logique (`useTaches`, `useTheme`) des composants, qui ne font plus qu'afficher.
- `services/erreurs.ts` : `api.ts` envoie les requêtes ; `erreurs.ts` transforme les réponses en erreur en messages pour l'utilisateur. Deux responsabilités, deux fichiers.
- `utils/dates.ts` : les dates sont le piège principal de cette application (voir sections 2.6 et 4.4) et doivent être traitées à un seul endroit.
- `constants/` : les valeurs d'état et la définition des vues servent à plusieurs fichiers ; écrites une seule fois, elles ne peuvent pas diverger. Ajouter une vue revient à ajouter une entrée dans `vues.ts`.
- `.env.production` : voir section 8.
- `.npmrc` : sans lui, `npm install` écrit `"^19.3.1"` dans `package.json`, ce qui autorise npm à installer plus tard une version plus récente. Avec `save-exact=true`, il écrit `"19.3.1"` : tout le monde installe la même version.
- `.nvmrc` : la version de Node est écrite dans le projet. Sur une autre machine, `nvm install`, lancé sans numéro dans `frontend/`, lit ce fichier, installe cette version et l'active.
- `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json` : le code de `src/` tourne dans le navigateur et `vite.config.ts` dans Node. Deux configurations séparent leurs types : `process.env` est refusé dans `src/`, et `document` dans `vite.config.ts`.
- `src/vite-env.d.ts` : déclare `VITE_API_URL`. Avec `strictImportMetaEnv`, une faute comme `VITE_API_UR` est refusée à la vérification des types.
- `BoutonTheme.tsx` : la bascule de thème a sa propre logique et ses propres règles d'accessibilité ; la Navbar ne fait que la placer.
- `Dialogue.tsx` : le formulaire et la confirmation de suppression utilisent la même fenêtre `<dialog>`.
- `PageIntrouvable.tsx` : une URL inconnue doit afficher un message, pas une page blanche.

### 4.2 Le point de départ, et comment suivre le fil

**Tout part de `index.html`**, qui charge `src/main.tsx`. `main.tsx` démarre React et affiche `App.tsx`. `App.tsx` décide quelle page afficher selon l'URL.

Pour comprendre un écran, on suit toujours le même chemin :

1. `App.tsx` : quelle route affiche quelle page ;
2. la page (`pages/Taches.tsx`) : quelles données elle demande, quelles actions elle passe aux composants ;
3. `hooks/useTaches.ts` : comment les données sont chargées et modifiées ;
4. `services/api.ts` : quelle route de l'API est appelée ;
5. [ARCHITECTURE.md](ARCHITECTURE.md) : ce que fait l'API ensuite.

Dans VS Code, **F12** (Atteindre la définition) sur un nom importé ouvre le fichier où il est défini, et **Alt+←** ramène à l'endroit précédent.

### 4.3 Pages et composants

| Nom | Défini dans | Utilisé par | Rôle | Données reçues (props) | Appels à l'API | État |
|---|---|---|---|---|---|---|
| `App` | `src/App.tsx` | `main.tsx` | Place la Navbar et la zone `<main>`, déclare les routes | — | aucun | ⏳ |
| `Accueil` | `pages/Accueil.tsx` | `App.tsx`, route `/` | Hero et présentation | — | aucun | ⏳ |
| `Taches` | `pages/Taches.tsx` | `App.tsx`, route `/taches/:vue` | Lit la vue dans l'URL, appelle `useTaches`, ouvre et ferme le formulaire et la confirmation, gère l'ouverture du menu sur téléphone | — (lit `:vue` avec `useParams`) | toutes, par `useTaches` | ⏳ |
| `PageIntrouvable` | `pages/PageIntrouvable.tsx` | `App.tsx` (route `*`), `Taches.tsx` (vue inconnue) | Message et lien vers l'accueil | — | aucun | ⏳ |
| `Navbar` | `components/Navbar.tsx` | `App.tsx` | Lien d'évitement, nom « Hype Motiv » (qui sert de logo), liens Accueil et Mes tâches, place `BoutonTheme` | — | aucun | ⏳ |
| `BoutonTheme` | `components/BoutonTheme.tsx` | `Navbar` | Bascule jour / nuit | — (utilise `useTheme`) | aucun | ⏳ |
| `Hero` | `components/Hero.tsx` | `Accueil` | Titre, phrase de présentation, bouton vers les tâches | — | aucun | ⏳ |
| `Sidebar` | `components/Sidebar.tsx` | `Taches` | Liens des quatre vues avec leur compteur, bouton « Ajouter une tâche » ; panneau escamotable sur téléphone | `compteurs`, `ouverte`, `onFermer`, `onAjouter` | aucun | ⏳ |
| `ListeTaches` | `components/ListeTaches.tsx` | `Taches` | Affiche, selon le cas : chargement, erreur, liste vide ou liste de `LigneTache` | `taches`, `statut`, `erreur`, `vue`, `onCocher`, `onModifier`, `onSupprimer`, `onReessayer` | aucun | ⏳ |
| `LigneTache` | `components/LigneTache.tsx` | `ListeTaches` | Une tâche : case à cocher, titre, description, échéance, état, boutons Modifier et Supprimer | `tache`, `onCocher`, `onModifier`, `onSupprimer` | aucun | ⏳ |
| `FormulaireTache` | `components/FormulaireTache.tsx` | `Taches`, à l'intérieur d'un `Dialogue` | Ajout et modification : champs, validation, messages d'erreur, envoi ; en modification, affiche la date de création et de modification à l'heure locale | `tacheInitiale` (absente pour un ajout), `dateParDefaut`, `onEnregistrer`, `onAnnuler` | aucun directement : `onEnregistrer` vient de `useTaches` | ⏳ |
| `Dialogue` | `components/Dialogue.tsx` | `Taches` | Enveloppe l'élément `<dialog>` : titre, fermeture par Échap, focus | `titre`, `ouvert`, `onFermer`, `children` | aucun | ⏳ |

### 4.4 Hooks, utilitaires et constantes

| Nom | Défini dans | Utilisé par | Pourquoi il existe | État |
|---|---|---|---|---|
| `useTaches(vue)` | `hooks/useTaches.ts` | `Taches.tsx` | Charge la liste de la vue et les compteurs, annule la requête précédente quand la vue change (et ignore cette annulation : ce n'est pas une erreur), et fournit `ajouter`, `modifier`, `cocher`, `supprimer`, `recharger`. Renvoie `taches`, `compteurs`, `statut` (`chargement`, `pret`, `erreur`), `erreur` et le dernier message à annoncer. | ⏳ |
| `useTheme()` | `hooks/useTheme.ts` | `BoutonTheme` | Lit le thème déjà appliqué par le script de `index.html`, le change, mémorise le choix et suit le réglage du système tant que l'utilisateur n'a rien choisi. | ⏳ |
| `aujourdhui()`, `decalerJours()` | `utils/dates.ts` | `useTaches`, `FormulaireTache` | La date du jour de l'utilisateur au format `AAAA-MM-JJ`, et « demain » ou « hier » pour les filtres. Deux pièges évités ici : `new Date().toISOString()` donne la date **UTC** (donc la veille ou le lendemain près de minuit), et ajouter 24 h en millisecondes donne une mauvaise date le jour du passage à l'heure d'hiver, qui dure 25 h. On décale donc le **jour du calendrier** (`new Date(annee, mois, jour + 1)`). | ⏳ |
| `formaterEcheance()` | `utils/dates.ts` | `LigneTache` | Affiche `date_echeance` (« 20 nov. 2026 »). La chaîne `"2026-11-20"` est découpée en année, mois et jour, et jamais passée à `new Date("2026-11-20")`, qui la lit comme minuit UTC et l'affiche le 19 sur le continent américain. | ⏳ |
| `formaterHorodatage()` | `utils/dates.ts` | `FormulaireTache` | Affiche `date_creation` et `date_maj` à l'heure locale (« 18 nov. 2026 à 22:30 ») avec `Intl.DateTimeFormat("fr-FR", …)`, **sans** option `timeZone` : le navigateur applique le fuseau de l'appareil et ses changements d'heure. | ⏳ |
| `ETATS`, `LIBELLES_ETAT` | `constants/etats.ts` | `FormulaireTache`, `LigneTache`, `useTaches` | Les valeurs exactes attendues par l'API (`"a_faire"`, `"en_cours"`, `"terminee"`) et leur libellé affiché, écrits une seule fois. Copie côté front de `Etat` (voir ARCHITECTURE.md). | ⏳ |
| `VUES` | `constants/vues.ts` | `Sidebar`, `Taches`, `useTaches` | Pour chaque vue : son adresse (`en-retard`), son libellé, les filtres envoyés à l'API (`terminee`, `date_echeance_min`, `date_echeance_max`), la date proposée par défaut et le message affiché si elle est vide. | ⏳ |

### 4.5 `services/api.ts` et `services/erreurs.ts`

**Ce que le front reçoit.** Une tâche a la forme décrite dans ARCHITECTURE.md : `{ id, titre, description, etat, date_echeance, date_creation, date_maj }`. `date_echeance` est une date de calendrier (`"2026-11-20"`) ; `date_creation` et `date_maj` sont des horodatages UTC au format ISO 8601, avec leur décalage (`"2026-11-16T00:00:00Z"` ; `Z` est l'écriture courte de `+00:00`). Les noms sont en snake_case, comme en base et dans le code Python : le front lit `tache.date_echeance`.

**Ce que le front envoie.** Uniquement `titre`, `description`, `etat` et `date_echeance` (`POST`, `PUT`) ; pour `PATCH`, seulement les champs modifiés (`{"etat": "terminee"}` pour cocher, `{"etat": "a_faire"}` pour décocher). Jamais `id`, `date_creation` ni `date_maj`, ni aucun autre champ : l'API refuse tout champ qu'elle ne connaît pas (`422`, type `extra_forbidden`). Jamais `null` pour `titre`, `etat` ou `date_echeance` (l'API répond `422`) ; une description vide est envoyée comme `null`, jamais comme `""`.

**Trois règles d'écriture des requêtes :**

1. **Les chemins sont écrits exactement comme les déclare l'API** (dans `app/api/taches.py`) : `/taches/` avec la barre oblique finale pour la liste et l'ajout, `/taches/4` et `/taches/compteurs` sans. Sinon FastAPI répond par une redirection vers l'autre forme, et derrière nginx cette redirection pointe vers une adresse que le navigateur ne peut pas joindre (`http://api:8000/…`, voir section 9).
2. **Les paramètres d'URL sont construits avec `URLSearchParams`**, jamais en collant des chaînes : il encode les espaces et les accents (`"terminee"` devient `Termin%C3%A9e`). Les filtres absents ne sont pas ajoutés, sinon `URLSearchParams` écrirait le texte `undefined` dans l'URL.
3. **Le signal d'annulation et le délai maximal sont combinés** : `AbortSignal.any([signal, AbortSignal.timeout(10000)])`. Les deux cas se distinguent par le nom de l'erreur levée par `fetch` : `AbortError` (annulation voulue, transmise telle quelle et ignorée par `useTaches`) ou `TimeoutError` (délai dépassé, traité comme un serveur injoignable).

| Fonction | Défini dans | Requête envoyée | Codes traités | Ce que reçoit l'appelant | État |
|---|---|---|---|---|---|
| `requete(chemin, options)` (interne, non exportée) | `api.ts` | Toutes : ajoute `VITE_API_URL` devant le chemin, envoie et lit du JSON, combine annulation et délai de 10 s | `2xx` : renvoie le JSON. Tout autre code : lève une `ErreurApi`. Réseau coupé ou délai dépassé : `ErreurApi` avec le statut `0`. Annulation voulue : `AbortError` transmise sans transformation | — | ⏳ |
| `ErreurApi` (classe) | `erreurs.ts` | — | — | `statut` (code HTTP, ou `0` si l'API est injoignable), `message` en français pour l'utilisateur, `champs` (pour un `422` : un message français par champ, par exemple `{ titre: "Ce champ ne peut pas être vide." }`) | ⏳ |
| `traduireErreurs422(detail)` | `erreurs.ts` | — | `422` | les messages français par champ, à partir du `type` de chaque erreur Pydantic (table en section 6) | ⏳ |
| `listerTaches(filtres, signal)` | `api.ts` | `GET /taches/?terminee=…&date_echeance_min=…&date_echeance_max=…` | `200`, `0`, `5xx` | un tableau de tâches, trié | ⏳ filtres à créer côté API |
| `compterTaches(date_ref, signal)` | `api.ts` | `GET /taches/compteurs?date_ref=AAAA-MM-JJ` | `200`, `0`, `5xx` | `{ aujourdhui, prochainement, en_retard, terminees }` | ⏳ route à créer, déclarée **avant** `/taches/{tache_id}` |
| `creerTache(donnees)` | `api.ts` | `POST /taches/` avec `{ titre, description, etat, date_echeance }` | `201`, `422`, `0`, `5xx` | la tâche créée, avec son `id` et ses dates | ⏳ |
| `modifierTache(id, donnees)` | `api.ts` | `PUT /taches/{id}` avec `{ titre, description, etat, date_echeance }` | `200`, `404`, `422`, `0`, `5xx` | la tâche modifiée | ⏳ |
| `changerEtat(id, etat)` | `api.ts` | `PATCH /taches/{id}` avec `{ etat }` | `200`, `404`, `422`, `0`, `5xx` | la tâche modifiée | ⏳ route à créer |
| `supprimerTache(id)` | `api.ts` | `DELETE /taches/{id}` | `200`, `404`, `0`, `5xx` | la tâche supprimée | ⏳ |

`GET /taches/{tache_id}` n'est pas utilisée par le front dans cette version : le formulaire de modification reçoit la tâche déjà présente dans la liste.

### 4.6 Cinq pièges de lecture

1. **Aucun composant n'appelle `fetch`.** Tout passe par `useTaches`, qui appelle `services/api.ts`. Si un composant semble « charger » quelque chose, c'est qu'il l'a reçu par ses props.
2. **`onCocher`, `onModifier`, `onSupprimer` ne sont pas définies dans `LigneTache`.** Elles arrivent par les props, depuis `Taches.tsx` (en passant par `ListeTaches`). F12 sur `onCocher` dans `LigneTache` mène à la prop, pas à la fonction : il faut remonter au parent.
3. **En développement, chaque chargement apparaît deux fois** dans l'onglet Réseau du navigateur. Le mode strict de React (`StrictMode`, dans `main.tsx`) monte les composants deux fois pour repérer les effets mal nettoyés ; la première requête est annulée (statut *canceled*). C'est normal, cela n'arrive pas en production, et aucun message d'erreur ne doit s'afficher.
4. **Le JavaScript du front s'exécute dans le navigateur, pas dans le conteneur `front`.** Il ne connaît donc pas les noms du réseau Docker (`api`, `db`) : il appelle `http://localhost:8000` en développement et `/api` en production (voir section 9).
5. **Deux sortes de dates.** `date_echeance` est un jour du calendrier (`"2026-11-20"`, sans heure ni fuseau) ; `date_creation` et `date_maj` sont des instants (`"2026-11-18T21:30:00Z"`, en UTC). Elles ne se lisent pas et ne s'affichent pas avec les mêmes fonctions (section 4.4).

### 4.7 Règles d'organisation

1. Un composant = un seul élément = un seul rôle = un seul fichier, sauf quand un regroupement est vraiment nécessaire et pratique.
2. Les pages assemblent les composants. Elles ne contiennent ni `fetch`, ni logique métier, ni gros bloc de JSX.
3. La logique va dans `hooks/`, les appels à l'API dans `services/api.ts`.
4. Pas de fichier fourre-tout (`utils.ts`, `helpers.ts`, `common.tsx`, `shared.ts`, `misc.ts`, `types.ts` général). Chaque fichier porte le nom de son rôle exact, comme `utils/dates.ts`.
5. `theme.css` contient seulement les variables de la charte, et `global.css` seulement les imports et les règles de base.

---

## 5. Le trajet d'une action : cocher une tâche

L'utilisateur coche « Courses » (`id` 4) dans la vue Aujourd'hui.

```
LigneTache : la case change → onCocher(tache)                              components/LigneTache.tsx
 → Taches : onCocher est la fonction cocher fournie par useTaches          pages/Taches.tsx
 → useTaches.cocher(tache)                                                 hooks/useTaches.ts
     → retire tout de suite « Courses » de la liste affichée (mise à jour optimiste)
     → changerEtat(4, "terminee")                                          services/api.ts
         → requete() : PATCH http://localhost:8000/taches/4   {"etat": "terminee"}
         → le navigateur envoie d'abord une requête OPTIONS (vérification CORS : méthode PATCH + JSON)
             ← CORSMiddleware répond : l'origine http://localhost:5173 est autorisée   backend/app/main.py
         → FastAPI vérifie le JSON avec le schéma de modification partielle   (sinon : 422)
         → la route PATCH appelle la fonction de crud correspondante          app/api/taches.py → app/crud/tache.py
             → db.get(Tache, 4), etat = "terminee", date_maj = datetime.now(timezone.utc), commit
             → UPDATE tache SET etat = 'terminee', date_maj = '2026-11-18 21:30:00+00' WHERE id = 4
               → PostgreSQL (conteneur db)
         ← 200 et la tâche modifiée, en JSON ("date_maj": "2026-11-18T21:30:00Z")
     ← requete() renvoie la tâche sous forme d'objet JavaScript
     → useTaches recharge les compteurs : Aujourd'hui −1, Terminées +1
     → annonce « Courses terminée » dans la zone d'annonces (lue par les lecteurs d'écran)

En cas d'erreur (404, 500, API injoignable) :
     → « Courses » reprend sa place dans la liste, et un message explique ce qui s'est passé
```

Les noms exacts du schéma et de la fonction de `crud` pour PATCH seront fixés à l'étape correspondante et reportés dans ARCHITECTURE.md.

---

## 6. Gestion des états et des erreurs

| Situation | Détectée où | Ce que voit l'utilisateur |
|---|---|---|
| Chargement de la liste | `useTaches` (`statut` = `chargement`) | « Chargement des tâches… » à la place de la liste. Les compteurs gardent leur dernière valeur. |
| Liste vide | `useTaches` (tableau vide) | Un message propre à la vue : « Rien de prévu aujourd'hui. », « Rien de prévu pour les prochains jours. », « Aucune tâche en retard. », « Aucune tâche terminée pour l'instant. » Dans Aujourd'hui et Prochainement, un bouton « Ajouter une tâche » suit le message. |
| Requête annulée volontairement (changement de vue, `StrictMode`, page quittée) | `requete()` : `AbortError`, ignorée par `useTaches` | **Rien.** Ce n'est pas une erreur : aucun message, aucun changement d'affichage. |
| API injoignable (serveur arrêté, réseau coupé) | `requete()` : `ErreurApi`, statut `0` | Un bandeau d'alerte : « Impossible de joindre le serveur. Vérifiez votre connexion, puis réessayez. » et un bouton « Réessayer ». Si un formulaire est ouvert, il reste ouvert et la saisie est conservée. |
| Délai de 10 s dépassé | `requete()` : `TimeoutError` → `ErreurApi`, statut `0` | « Le serveur ne répond pas. Réessayez dans un instant. » Après un ajout ou une modification, la liste est rechargée avant tout nouvel essai : le serveur a pu enregistrer malgré le délai dépassé, et renvoyer la même demande créerait un doublon. |
| `404` lors d'une modification, d'une case cochée ou d'une suppression | `ErreurApi`, statut `404` | « Cette tâche n'existe plus (elle a peut-être été supprimée dans un autre onglet). » La liste et les compteurs sont rechargés. |
| `422`, données refusées | `ErreurApi`, statut `422`, avec `champs` | Le formulaire reste ouvert ; un message **en français** s'affiche sous chaque champ concerné (table ci-dessous) et le focus va sur le premier champ en erreur. La validation dans le navigateur évite ce cas ; le `422` sert de filet de sécurité. |
| `500`, erreur du serveur | `ErreurApi`, statut `5xx` | « Le serveur a rencontré une erreur. Réessayez dans un instant. » |
| Échec de la case à cocher | `useTaches.cocher` | La tâche reprend sa place, avec le message correspondant au cas (une des lignes ci-dessus). |
| Double clic sur « Enregistrer » | `FormulaireTache` | Le bouton est désactivé pendant l'envoi : une seule tâche est créée. |
| URL ou vue inconnue | `App.tsx` (route `*`), `Taches.tsx` | « Page introuvable » et un lien vers l'accueil. |
| Mémoire du navigateur bloquée (`localStorage`, en navigation privée stricte) | script de thème et `useTheme` | Rien de visible : le thème du système s'applique, le choix n'est simplement pas mémorisé. |

**Traduction des erreurs `422`.** FastAPI renvoie une liste d'erreurs Pydantic ; chacune a un `loc` (où : `["body", "titre"]`), un `type` (quoi : code stable) et un `msg` (texte anglais, jamais affiché). `traduireErreurs422` choisit le message à partir du `type` :

| `type` Pydantic | Message affiché sous le champ |
|---|---|
| `missing` | « Ce champ est obligatoire. » |
| `string_too_short` | « Ce champ ne peut pas être vide. » |
| `string_type` | « Ce champ doit contenir du texte. » |
| `enum` | « Choisissez un état dans la liste. » |
| `date_parsing`, `date_from_datetime_parsing`, `date_type` | « Cette date n'est pas valide. » |
| `extra_forbidden` | Message général : « La demande a été refusée par le serveur. » C'est une erreur de développement (un champ que l'API ne connaît pas, souvent une faute de nom) : le détail part dans la console. |
| tout autre code | « Cette valeur a été refusée. » |

Une erreur dont le `loc` ne correspond à aucun champ du formulaire (paramètre d'URL, corps illisible) donne un message général : « La demande a été refusée par le serveur. »

Les messages d'erreur sont dans une zone `role="alert"` (lue immédiatement par les lecteurs d'écran), les confirmations dans une zone `role="status"` (lue sans interrompre). Jamais de message technique (`TypeError`, `Failed to fetch`, texte `msg` de Pydantic) à l'écran : le détail brut part dans la console.

---

## 7. Charte graphique et accessibilité

Seuils WCAG 2.2, niveau AA : **4,5** pour le texte courant, **3** pour le grand texte (à partir de 24 px, ou 18,7 px en gras), pour les bordures des composants (champs, case à cocher) et pour le contour de focus. Les contrastes ci-dessous ont été calculés avec la formule WCAG ; quand le fond est un dégradé, ils sont donnés pour ses deux extrémités.

### 7.1 Thème nuit — la palette de la maquette Figma

Fond de page : dégradé `#20136A` → `#1111AF`. Contrastes donnés « sur `#20136A` · sur `#1111AF` ».

| Rôle | Variable | Valeur | Contraste |
|---|---|---|---|
| Fond de page, dégradé | `--couleur-fond-debut`, `--couleur-fond-fin` | `#20136A` → `#1111AF` | — |
| Surfaces (Navbar, barre latérale, dialogues) | `--couleur-surface` | `#20136A` | — |
| Texte principal | `--couleur-texte` | `#FFFFFF` | 15,4 · 12,2 |
| Texte secondaire (descriptions, dates, compteurs) | `--couleur-texte-secondaire` | `#CFC9FF` | 9,9 · 7,8 |
| Nom de l'application | `--couleur-marque` | `#ECC100` | 8,9 · 7,1 |
| Fond des boutons principaux | `--couleur-bouton-fond` | `#AF117B` | texte blanc : 6,6 |
| Fond des boutons au survol | `--couleur-bouton-fond-survol` | `#8E0E64` | texte blanc : 8,8 |
| Texte des boutons | `--couleur-bouton-texte` | `#FFFFFF` | — |
| Accent utilisé comme texte (liens, vue active) | `--couleur-accent` | `#FF8AD0` | 7,2 · 5,7 |
| Bordures (champs, case à cocher, séparateurs) | `--couleur-bordure` | `#9D97E0` | 5,8 · 4,6 |
| Contour de focus | `--couleur-focus` | `#ECC100` | 8,9 · 7,1 |
| Erreur, échéance dépassée | `--couleur-danger` | `#FFB4AB` | 9,1 · 7,2 |
| Fond du bouton Supprimer | `--couleur-danger-fond` | `#B3261E` | texte blanc : 6,5 |

**Interdit en thème nuit :** `#AF117B` comme couleur de **texte** (2,3 · 1,9). Il ne sert que de fond de bouton, avec du texte blanc.

### 7.2 Thème jour

Fond de page : dégradé `#FFFFFF` → `#F4F1FF` (lavande). Contrastes donnés « sur `#FFFFFF` · sur `#F4F1FF` ».

| Rôle | Variable | Valeur | Contraste |
|---|---|---|---|
| Fond de page, dégradé | `--couleur-fond-debut`, `--couleur-fond-fin` | `#FFFFFF` → `#F4F1FF` | — |
| Surfaces (Navbar, barre latérale, dialogues) | `--couleur-surface` | `#FFFFFF` | — |
| Texte principal | `--couleur-texte` | `#20136A` | 15,4 · 13,8 |
| Texte secondaire | `--couleur-texte-secondaire` | `#55508A` | 7,2 · 6,5 |
| Nom de l'application | `--couleur-marque` | `#806500` | 5,6 · 5,0 |
| Fond des boutons principaux | `--couleur-bouton-fond` | `#AF117B` | texte blanc : 6,6 |
| Fond des boutons au survol | `--couleur-bouton-fond-survol` | `#8E0E64` | texte blanc : 8,8 |
| Texte des boutons | `--couleur-bouton-texte` | `#FFFFFF` | — |
| Accent utilisé comme texte | `--couleur-accent` | `#AF117B` | 6,6 · 5,9 |
| Bordures | `--couleur-bordure` | `#7A76A8` | 4,2 · 3,8 |
| Contour de focus | `--couleur-focus` | `#1111AF` | 12,2 · 11,0 |
| Erreur, échéance dépassée | `--couleur-danger` | `#B3261E` | 6,5 · 5,9 |
| Fond du bouton Supprimer | `--couleur-danger-fond` | `#B3261E` | texte blanc : 6,5 |

**Interdit en thème jour :** le jaune `#ECC100` (1,7 · 1,5). L'or foncé `#8A6D00`, envisagé au départ, ne passe pas sur le lavande (4,4) : il est remplacé par `#806500`, très proche à l'œil, qui passe sur les deux fonds.

### 7.3 Fonctionnement de la bascule

1. **Avant l'affichage.** Un court script placé dans le `<head>` de `frontend/index.html` lit le choix mémorisé (`localStorage`, clé `theme`). S'il n'y en a pas, il lit le réglage du système (`prefers-color-scheme`). Puis il pose `data-theme="jour"` ou `data-theme="nuit"` sur la balise `<html>`. Ce script tourne avant que la page soit dessinée. S'il était dans React, qui démarre après le premier affichage, la page apparaîtrait d'abord dans le mauvais thème, puis changerait.
2. **Dans `theme.css`.** `:root` contient les valeurs du thème nuit ; `:root[data-theme="jour"]` redéfinit **les mêmes variables** avec les valeurs du thème jour. Les composants utilisent seulement les classes Tailwind de la charte, qui lisent ces variables. Chaque thème déclare aussi `color-scheme` (`dark` ou `light`), pour que les éléments dessinés par le navigateur (calendrier du champ date, case à cocher, barres de défilement) suivent le thème.
3. **Au clic sur `BoutonTheme`.** `useTheme` change `data-theme` et mémorise le choix. Tant que l'utilisateur n'a rien choisi, l'application suit les changements du réglage du système, même page ouverte.
4. **Robustesse.** Chaque accès à `localStorage` est protégé par `try`/`catch` : le navigateur peut le refuser (navigation privée stricte).
5. **Production.** Si nginx envoie un jour une politique de sécurité du contenu (CSP), le script du `<head>` devra y être autorisé par son empreinte (hash).

**Le bouton** est un vrai `<button>`, atteignable avec Tab et activable avec Entrée ou Espace. Son nom pour les lecteurs d'écran est fixe, « Mode nuit », et son état est donné par `aria-pressed` (`true` quand le thème nuit est actif). L'icône soleil / lune est décorative (`aria-hidden="true"`).

### 7.4 Polices et tailles

- **Police : Inter, pour tout le texte.** Elle est installée par npm avec Fontsource, en version variable (un seul fichier pour toutes les graisses), à une version fixée. Ses fichiers font partie du build : aucune requête vers Google Fonts (adresse IP des visiteurs non transmise, application utilisable hors connexion), et pas de dépendance à un service tiers. Son nom dans le CSS est `'Inter Variable'`. Police de secours : celle du système.
- **Classe `tabular-nums`** pour les heures et les chiffres (compteurs, dates) : chaque chiffre a la même largeur, et les colonnes ne bougent pas quand un nombre change.
- Toutes les tailles sont en `rem` (1 rem = 16 px par défaut) : l'application suit la taille de texte choisie par l'utilisateur dans son navigateur.

### 7.5 Responsive

- Le CSS est écrit d'abord pour le téléphone, puis complété pour les écrans larges (préfixe Tailwind `md:`, soit 48rem ou 768 px).
- Aucun défilement horizontal dès 320 px de large ; affichage correct avec un zoom de 200 %.
- Zones cliquables d'au moins 44 × 44 px (case à cocher, boutons, liens de la barre latérale).
- Sur téléphone, le bouton « Vues » indique si le panneau est ouvert (`aria-expanded`) et quel élément il contrôle (`aria-controls`). À l'ouverture, le focus va dans le panneau ; le reste de la page devient inactif (`inert`) ; à la fermeture, le focus revient sur le bouton « Vues ».
- Les animations (ouverture du panneau) sont supprimées si l'utilisateur a demandé à réduire les animations dans son système (`prefers-reduced-motion`).

### 7.6 Accessibilité

**Structure.** `<html lang="fr">` ; `<header>` pour la Navbar ; deux `<nav>` nommées (« Navigation principale », « Vues ») ; un seul `<main>` ; un titre `<h1>` par page (sur la page Tâches, le nom de la vue). Le titre de l'onglet change avec la page : « Aujourd'hui · Hype Motiv ».

**Clavier.** Tout est utilisable sans souris, dans l'ordre visuel. Le premier élément atteint avec Tab est un lien d'évitement « Aller au contenu », qui saute la Navbar. Le focus est toujours visible (contour de 3 px de la couleur `--couleur-focus`, décalé de 2 px) : jamais d'`outline: none` sans remplacement. Seuls des éléments natifs sont cliquables (`<button>`, `<a>`, `<input>`), jamais une `<div>`.

**Lecteurs d'écran.**

- La case à cocher porte le titre de la tâche : « Marquer comme terminée : Courses ».
- Les boutons à icône ont un nom qui inclut la tâche : « Modifier « Courses » », « Supprimer « Courses » ».
- Les compteurs sont lus avec leur sens : « Aujourd'hui, 3 tâches ».
- La vue active est signalée par `aria-current="page"` (ajouté automatiquement par `NavLink` de React Router).
- Pendant le chargement, la liste porte `aria-busy="true"`.
- La couleur n'est jamais la seule information : une échéance dépassée est rouge **et** accompagnée du texte « En retard ».

**Formulaires.**

- Chaque champ a une étiquette `<label>` visible, reliée au champ : pas de texte d'exemple qui sert d'étiquette et disparaît pendant la saisie.
- Les champs obligatoires (Titre, État, Date d'échéance) sont indiqués par le texte « (obligatoire) », pas seulement par une couleur ou un astérisque ; la Description porte la mention « (facultative) ».
- Un champ en erreur porte `aria-invalid="true"` et est relié à son message par `aria-describedby` : le lecteur d'écran lit le message en arrivant sur le champ.

**Vérification.** À chaque composant terminé : un parcours complet au clavier, puis l'audit Lighthouse (onglet « Lighthouse » des outils de développement de Chrome, rien à installer), avec un objectif de 100 en accessibilité, dans les deux thèmes.

### 7.7 Règles Tailwind

1. Pas de couleur en dur ni de valeur arbitraire comme `bg-[#123456]`.
2. Pas de classes `dark:` : les variables changent déjà avec le thème.
3. Jamais de classe construite comme `` `bg-${couleur}` `` : Tailwind lit le code sans l'exécuter, et cette classe n'existerait pas. Pour choisir une couleur selon une valeur, on utilise une table de classes complètes.
4. Si une liste de classes se répète, on crée un composant React, pas un `@apply`.
5. `main.tsx` importe seulement `styles/global.css`, qui importe dans l'ordre `tailwindcss`, la police, puis `theme.css`. Importé à part, `theme.css` ne donnerait aucune classe à Tailwind.

---

## 8. Configuration

### Variables d'environnement du front

Une seule variable, `VITE_API_URL`, mais deux fichiers, parce que sa valeur dépend de l'environnement et qu'elle est lue **au moment du build** :

| Fichier | Dans Git | Lu par | Valeur | Pourquoi |
|---|---|---|---|---|
| `frontend/.env` | non | `npm run dev` (développement) | `http://localhost:8000` | Propre à chaque machine ; créé à partir de `.env.example`. |
| `frontend/.env.example` | oui | personne (modèle) | `http://localhost:8000` | Montre quelles variables remplir. |
| `frontend/.env.production` | oui | `npm run build` (production) | `/api` | Le `.dockerignore` exclut `.env` de l'image (règle : aucun `.env` dans une image). Sans ce fichier, le build fait dans Docker ne trouverait aucune valeur et `VITE_API_URL` vaudrait `undefined`. Il ne contient aucune donnée sensible, il peut donc être publié. |

`services/api.ts` lit la variable avec `import.meta.env.VITE_API_URL`. Deux règles propres à Vite :

- **Seules les variables qui commencent par `VITE_` sont visibles dans le code du front**, et elles sont **écrites en clair dans les fichiers JavaScript compilés** : n'importe quel visiteur peut les lire. On n'y met donc jamais de secret.
- **Elles sont lues au moment du build** (`npm run build`), pas à l'exécution : changer leur valeur demande de recompiler (ou de relancer `npm run dev`). Pendant `npm run build`, `.env.production` est prioritaire sur `.env`.

### Ports

| Programme | Port sur la machine | Port dans le réseau Docker | Quand |
|---|---|---|---|
| Serveur Vite (front) | `127.0.0.1:5173` | `front:5173` | développement |
| nginx (front compilé) | `127.0.0.1:8080` | `front:80` | production |
| API (uvicorn) | `127.0.0.1:8000` | `api:8000` | développement ; en production, joint seulement par nginx |
| PostgreSQL | `127.0.0.1:5433` | `db:5432` | toujours |

Vite est lancé avec l'option `--strictPort` : si le port 5173 est occupé, il s'arrête avec un message, au lieu de passer en silence sur 5174, une origine que CORS refuserait.

### CORS

Le navigateur bloque par défaut les réponses d'une adresse différente de celle de la page : une page servie par `http://localhost:5173` qui appelle `http://localhost:8000` doit y être autorisée par l'API. ⏳ L'API autorisera les origines listées dans le `.env` de la racine (variable `CORS_ORIGINS`, détaillée dans ARCHITECTURE.md au moment de l'ajout).

- **Développement :** `CORS_ORIGINS=http://localhost:5173`.
- **Production :** nginx sert le front et l'API sous la même adresse, CORS n'intervient pas.
- **Piège :** l'origine doit être **exactement** celle de la barre d'adresse (protocole, nom et port, sans `/` final). Pour le navigateur, `http://localhost:5173` et `http://127.0.0.1:5173` sont deux origines différentes.

---

## 9. Assemblage de l'application

**La règle à retenir.** Le navigateur est **en dehors** de Docker : il joint les programmes par `localhost` et les ports publiés sur la machine. Les conteneurs se parlent **entre eux** par leur nom de service (`db`, `api`, `front`) et leur port interne. Le JavaScript de React s'exécute dans le navigateur : il est du premier côté, pas du second.

### En développement

```
Navigateur (Windows)
  │  http://localhost:5173  ─────────────►  conteneur front : vite --host 0.0.0.0, rechargement automatique
  │                                          (code de frontend/ monté ; node_modules dans un volume à part)
  │  le JavaScript de la page appelle
  │  http://localhost:8000  ─────────────►  conteneur api : uvicorn --host 0.0.0.0 --reload
  │  (CORS : origine localhost:5173)         (code de backend/ monté dans le conteneur)
  │                                             │  postgresql+psycopg2://…@db:5432/…
  │                                             ▼  (nom de service + port INTERNE)
  │  127.0.0.1:5433 (extension VS Code) ──►  conteneur db : PostgreSQL 17, volume todo_data
```

Le piège du port est expliqué dans ARCHITECTURE.md (section 10) : depuis la machine, la base est sur `localhost:5433` ; depuis le conteneur `api`, elle est sur `db:5432`.

### En production

```
Navigateur
  │  http://localhost:8080  ─────────────►  conteneur front : nginx
  │                                            ├─ /            → fichiers compilés (dist/)
  │                                            │                 toute URL inconnue → index.html
  │                                            └─ /api/…       → relayé vers http://api:8000/… (préfixe /api retiré)
  │                                                              │
  │                                          conteneur api : uvicorn --host 0.0.0.0 --root-path /api
  │                                                              │  db:5432
  │                                          conteneur db : PostgreSQL 17
```

« Toute URL inconnue → `index.html` » est indispensable : sans cette règle, recharger la page `/taches/en-retard` donnerait une erreur 404 de nginx, car ce fichier n'existe pas sur le disque ; c'est React Router, dans `index.html`, qui sait l'afficher.

### Quatre réglages indispensables dans Docker

1. **Vite et uvicorn écoutent sur `0.0.0.0`.** Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même. Les requêtes transmises par Docker arrivent par la carte réseau du conteneur, pas par cette adresse : un serveur qui n'écoute que sur `127.0.0.1` les refuse, et le navigateur affiche « connexion interrompue ». À ne pas confondre avec `127.0.0.1:` dans la rubrique `ports:` du `docker-compose.yml`, qui désigne la machine et qui reste en place : il empêche les autres ordinateurs du réseau d'accéder aux ports.
2. **`node_modules` a son propre volume.** En développement, le dossier `frontend/` de la machine est monté dans le conteneur pour le rechargement automatique ; ce montage cacherait le `node_modules` installé dans l'image. Un volume dédié, monté sur `node_modules`, le garde visible. Après un changement de dépendances : `docker compose up --build --renew-anon-volumes`, pour repartir du `node_modules` de la nouvelle image.
3. **Le front appelle les chemins exacts** (section 4.5). Quand un chemin ne correspond pas à une route à une barre oblique près (`/taches` au lieu de `/taches/`), FastAPI répond par une redirection vers l'autre forme, construite avec l'adresse qu'il voit : `http://api:8000/taches/`. Derrière nginx, le navigateur ne peut pas joindre cette adresse. Avec les chemins exacts, il n'y a jamais de redirection.
4. **`root_path="/api"` pour l'API derrière nginx** (option `--root-path /api` d'uvicorn, en production uniquement). nginx retire le préfixe `/api` avant de transmettre la requête ; `root_path` indique à FastAPI son adresse publique, pour que la documentation `/api/docs` aille chercher `/api/openapi.json` et non `/openapi.json`, qui n'existe pas côté navigateur.

### Les services du `docker-compose.yml` (⏳ détails fixés à l'étape Docker)

| Service | Image | Rôle | Démarre après |
|---|---|---|---|
| `db` | `postgres:17` (version fixée) | la base ; `healthcheck` avec `pg_isready` | — |
| `api` | construite depuis `backend/Dockerfile` | `alembic upgrade head`, puis uvicorn | `db` en bonne santé (`condition: service_healthy`) |
| `front` | construite depuis `frontend/Dockerfile` | dev : serveur Vite ; prod : nginx | `api` |

L'organisation prévue est celle documentée par Docker : un `docker-compose.yml` commun, un `docker-compose.override.yml` pour le développement (chargé automatiquement), un `docker-compose.prod.yml` pour la production.

### Démarrage complet en une commande

```bash
# depuis todo_fastapi/, après avoir créé .env et frontend/.env à partir des .env.example
docker compose up --build                                                  # développement
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d   # production
```

---

## 10. Feuille de route du front

La feuille de route complète du projet, front compris, est dans [ARCHITECTURE.md, section 12](ARCHITECTURE.md#12-feuille-de-route) : toutes les étapes dans l'ordre, avec leurs sous-étapes, ce que chacune produit et le commit attendu. Elle n'est écrite qu'à cet endroit, pour qu'une même case ne soit jamais cochée dans un document et oubliée dans l'autre. Le front y occupe les étapes 5 (l'interface), 6 (le front dans Docker) et 7 (tests du front et README).

**Déjà fait pour le front**

- [x] Cahier des charges validé (ce document), le 2026-11-18
- [x] Décision : une tâche décochée repasse à « A faire »
- [x] Décision : description facultative (un champ vide est envoyé comme `null`)

**Décidé avant l'étape 5**

- [x] Nom : « Hype Motiv » (nom technique `hype-motiv`) ; pas de logo dessiné, le nom en texte sert de logo ; icône d'onglet : un « H »
- [x] Police : Inter, installée par npm (Fontsource, version variable, version fixée)
