# INTêtes

Application web permettant aux étudiants de retrouver les photos d'un album où ils apparaissent, en déposant une photo de leur visage. Projet du module **PRO 8501** (projet informatique en Python, FISA 2A, Télécom SudParis).

- Cahier des charges v2.1 : [`docs/Cahier des charges v2 - INTêtes.pdf`](docs/Cahier%20des%20charges%20v2%20-%20INTêtes.pdf)
- Carnets de labo : [`docs/carnets-de-labo/`](docs/carnets-de-labo/)

---

## Lancement rapide (Docker)

```bash
git clone https://github.com/eldertek/TSP_2AFISA_8466.git
cd TSP_2AFISA_8466
./run.sh
```

*(Équivalent à `docker compose up -d --build`.)*

Une fois les conteneurs démarrés (`healthy`), l'application est accessible sur :

- **Site web** : http://localhost:8080
- **Compte administrateur créé automatiquement au démarrage** :
  - Identifiant : **`admin`**
  - Mot de passe : **`projetinfo1A`**

### Routes principales

| URL | Accès | Rôle |
|---|---|---|
| `/` | Connecté | Dépôt d'une photo de soi et affichage des résultats par similarité |
| `/indexing/` | Staff (`is_staff`) | Création/sélection d'un album et upload multi-photos vers Celery |
| `/admin/` | Staff | Interface d'administration Django (`Album`, `Photo`, `Person`, `Face`, `User`) |
| `/accounts/login/` | Public | Connexion |
| `/register/` | Public | Inscription réservée aux adresses `@telecom-sudparis.eu` et `@imt-bs.eu` |
| `/remove/` | Connecté (`POST`) | Retrait en un clic de ses empreintes biométriques de l'index (F7) |
| `/download/` | Connecté (`POST`) | Téléchargement en archive ZIP de la sélection de photos (F10) |
| `/ws/notifications/` | Connecté (`WebSocket`) | Notifications en temps réel lors de la publication de nouvelles photos (F8) |

---

## Architecture & Modèles de données

La stack orchestrée par [`compose.yaml`](compose.yaml) repose sur **6 services Docker** :

- **`nginx`** (`nginx:alpine`) : reverse proxy exposé sur le port `8080`, sert directement `/static/` et `/media/` via des volumes partagés et relaie HTTP + WebSockets vers `web`.
- **`web`** (Django + **Daphne ASGI**) : serveur applicatif web et WebSockets (`channels`), applique les migrations, collecte les statiques et initialise le compte `admin` au démarrage via [`entrypoint.sh`](entrypoint.sh).
- **`db`** (`postgres:17-alpine`) : base de données PostgreSQL avec healthcheck et volume persistant `postgres_data`.
- **`redis`** (`redis:7-alpine`) : broker/backend Celery et Channel Layer Redis (`channels-redis`) pour les WebSockets.
- **`worker_indexing`** (Celery `-Q indexing`) : traite en arrière-plan la détection des visages (**YuNet**) et l'extraction des empreintes biométriques (**SFace**, 128 flottants `float32` stockés en 512 octets).
- **`worker_search`** (Celery `-Q search`) : file prioritaire dédiée aux recherches par similarité cosinus (seuil OpenCV `0.363`), pour qu'une recherche ne soit pas bloquée par l'indexation d'un album.

### Graphe des modèles

![Graphe des modèles](docs/models.png)

*(Généré avec `django-extensions` : `python manage.py graph_models indexing auth -g -o docs/models.dot` puis `dot -Tpng docs/models.dot -o docs/models.png`.)*

---

## Roadmap

### Fait
- **T3** : Détection multi-échelle des visages (OpenCV YuNet `1600 px` + `640 px` fusionnés par NMS, support natif `.HEIC` via `pillow-heif`) et extraction d'empreintes (OpenCV SFace) dans `indexing/faces.py`.
- **T4** : Moteur de recherche par similarité cosinus (`search/service.py`) avec sélection du visage principal au premier plan et `select_related` pour éviter les requêtes N+1.
- **T5** : Interface web complète aux couleurs de Déclic (galerie photo avec scores, recherche dynamique en **HTMX**, responsive mobile, bilingue FR/EN avec sélecteur de langue et habillage des pages d'erreur `403`/`404`/`500`).
- **T6** : Regroupement automatique des visages en personnes anonymes (F3, `assign_person` dans `indexing/faces.py`).
- **T7** : Modèles relationnels (`Album`, `Photo`, `Person`, `Face`), migrations dans Git et enregistrement complet dans l'admin Django.
- **T8** : Inscription et connexion réservées aux adresses académiques (`@telecom-sudparis.eu`, `@imt-bs.eu`).
- **T10** : Retrait de l'index en un clic (`/remove/`, backend + bouton avec confirmation) et gestion des albums/visages via `/admin/`.
- **F10** : Sélection de photos dans la galerie et téléchargement en une seule archive ZIP (`/download/`) avec contrôle d'accès.
- **T11** : Notifications en temps réel de bout en bout via Django Channels, Daphne (ASGI), Redis (`/ws/notifications/`, déclenché depuis `worker_indexing`) et client WebSocket côté front.
- **T12 & T13** : Intégration de bout en bout et recette sur la stack Docker complète.
- **T15** : Architecture asynchrone Redis + Celery avec deux files dédiées (`indexing` et `search`).
- **F1** : Page `/indexing/` réservée au staff permettant de créer/choisir un album et d'uploader plusieurs photos d'un coup.
- **Pages d'erreur** : templates personnalisés `403.html`, `404.html` et `500.html` (testés).
- **Docker & CI/CD** : `Dockerfile` (Daphne ASGI), `compose.yaml` (PostgreSQL, Nginx, Redis, workers Celery, healthchecks), `run.sh`, 23 tests automatisés et pipeline GitHub Actions (`.github/workflows/ci.yml`).

### À faire / Optionnel
- **T9** *(optionnel)* : Déploiement sur le serveur MiNET et sauvegarde automatisée.

---

## Développement local, Tests & Qualité

### Installation hors Docker

```bash
python -m venv .venv
source .venv/bin/activate        # sous Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

### Lancer les tests

```bash
python manage.py test
```

Les tests (détection YuNet, empreintes SFace, contrôle d'accès 302/403/200 sur `/indexing/`, upload multi-photos avec mock Celery, validation des mails académiques, recherche par similarité et retrait en un clic) s'appuient sur les photos NASA du domaine public dans `tests/donnees/` (sources dans [`tests/donnees/SOURCES.md`](tests/donnees/SOURCES.md)).

### Formatage et CI/CD

Le code est formaté avec **black** et **isort** (configuration dans [`pyproject.toml`](pyproject.toml) et [`.pre-commit-config.yaml`](.pre-commit-config.yaml)). Le workflow GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) exécute automatiquement à chaque push et pull request :
- `isort --check` et `black --check` ;
- `python manage.py check` et `python manage.py makemigrations --check --dry-run` ;
- `python manage.py test` ;
- `docker build`.

---

## Données personnelles (RGPD)

Une empreinte faciale est une donnée biométrique sensible (article 9 du RGPD). Aucune photo d'étudiant réelle n'est versionnée dans ce dépôt (seules des photos du domaine public de la NASA sont utilisées pour les tests). Tout utilisateur peut supprimer ses empreintes biométriques de l'index en un clic via `/remove/` sans altérer les photos originales des albums.
