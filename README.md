# Reach My Goals — CRM (projet de démonstration)

> Ce dépôt démontre **`gencode-kit`** (voir `.claude/`), un kit de commandes, skills
> et blueprints Claude Code que j'ai conçu pour produire des applications de bout en
> bout — spécification, écrans, implémentation, ajout de fonctionnalités, tests,
> audit de sécurité — à partir d'un besoin exprimé en langage naturel, avec la
> rigueur d'un vrai processus d'ingénierie plutôt qu'un simple enchaînement de
> prompts.
>
> **Aucune ligne de code de ce dépôt n'a été écrite à la main** — mais le projet
> n'a rien d'automatique pour autant : chaque étape (cadrage des exigences, choix
> d'architecture, arbitrages de sécurité, validation des deltas avant
> implémentation) est passée par ma revue. Le CRM lui-même est un cas d'usage
> volontairement générique : ce n'est pas ce qu'il fait qui compte ici, mais le
> processus qui l'a produit.

## Pourquoi ce dépôt (pour un lecteur qui évalue ma capacité à livrer, pas mon débit de frappe)

- **Un kit réutilisable, pas un one-shot** (`.claude/`) : commandes (`/spec`, `/screens`, `/implement`, `/add`, `/fix`, `/test`, `/documentation`, `/check-spec`, `/security-audit`), blueprints par domaine métier (CRM, SaaS multi-tenant, e-commerce, RAG chatbot…) et skills transverses (sécurité OWASP, auth, pagination, caching…) — conçu pour être réemployé sur d'autres projets, pas jetable.
- **Discipline spec-first** : rien n'est codé sans exigence formalisée et tracée (`spec-final.md`, identifiants `FR-`/`NFR-`/`AC-`/`EC-` permanents, jamais réutilisés même quand une exigence est retirée) — un niveau de traçabilité qu'on trouve rarement même dans des équipes humaines.
- **Analyse d'impact avant modification** : toute évolution passe par une cartographie des dépendances (`FILE_LINKS.md`) et un delta explicite (fichiers créés/modifiés/non touchés) validé avant implémentation — jamais de modification à l'aveugle d'un système existant.
- **Revue critique, pas de confiance aveugle dans la génération** : à mi-projet, le processus a détecté un conflit entre une nouvelle demande (CRUD sur les notes) et un choix d'architecture déjà en place (notes conçues comme immuables) — signalé et arbitré avant d'agir, jamais tranché silencieusement.
- **Audit de sécurité réel, pas cosmétique** : l'audit OWASP a identifié une XSS stockée réellement exploitable (escalade vers une session Admin) et une faille d'autorisation après transfert de propriété — deux vulnérabilités concrètes, corrigées avec tests de non-régression à l'appui, pas une checklist cochée sans preuve.
- **Qualité vérifiée, pas déclarée** : chaque livraison passe par les tests (couverture ≥80% imposée), un typecheck strict, du lint, et une vérification fonctionnelle réelle (serveur démarré, endpoints appelés, résultats observés) avant d'être considérée terminée.

Mon rôle sur ce projet : cadrer les exigences, arbitrer les décisions de scope et de sécurité, valider chaque delta avant implémentation, relire et challenger chaque livrable — l'architecte et le relecteur de bout en bout, pas l'auteur du code au clavier.

---

CRM interne permettant de gérer des fiches entreprises et dirigeants, des tâches et objectifs, avec enrichissement automatique via API tierce, import CSV en masse et tableaux de bord de suivi.

Voir `spec-final.md` (exigences) et `screens-final.md` (écrans) pour le contrat fonctionnel complet.

## Stack

- **Backend** : Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL, Alembic
- **Frontend** : Next.js 16, React 19, TypeScript, Tailwind CSS
- **Base de données** : PostgreSQL 16

## Architecture

```
backend/app/
  api/        routes HTTP — orchestration uniquement (ownership + délégation aux services)
  services/   logique métier (requêtes DB, autorisation, appel API tierce d'enrichissement)
  models/     tables SQLAlchemy
  schemas/    contrats Pydantic entrée/sortie
  domain/enums/  enums métier partagés (dupliqués côté frontend dans lib/types.ts)
  core/       configuration, exceptions typées, rate limiting, logging

frontend/
  app/(app)/       pages authentifiées (dashboard, entreprises, tâches, objectifs, admin)
  components/      composants UI et métier partagés
  lib/             client HTTP authentifié, contexte d'auth, types partagés
```

Voir `CODEBASE.md` pour la carte détaillée des modules et des flux métier (enrichissement dirigeants, extension Chrome, import CSV, RBAC), et `FILE_LINKS.md` pour la cartographie des liens entre fichiers (utile avant toute modification).

## Prérequis

- Docker et Docker Compose (méthode recommandée), **ou** :
  - Python 3.11+ avec [uv](https://docs.astral.sh/uv/)
  - Node.js 20+ avec npm
  - PostgreSQL 16

## Démarrage rapide (Docker)

`docker-compose.yml` est un compose de **production** : aucun secret n'y est en dur (mot de passe PostgreSQL, `JWT_SECRET`, `ALLOWED_ORIGINS`...), tout est lu depuis un `.env` à la racine — `docker compose up` refuse explicitement de démarrer si une valeur requise manque.

```bash
# 1. Générer le fichier d'environnement (jamais commité)
cp .env.example .env
sed -i "s#^POSTGRES_PASSWORD=.*#POSTGRES_PASSWORD=$(openssl rand -base64 32)#" .env
sed -i "s#^JWT_SECRET=.*#JWT_SECRET=$(openssl rand -base64 48)#" .env
# puis éditer ALLOWED_ORIGINS, ENRICHMENT_API_KEY, NEXT_PUBLIC_* dans .env

# 2. Lancer la stack complète (backend, frontend, base de données)
docker compose up -d --build
```

- Backend : http://localhost:8000 (`/docs` désactivé — `DEBUG=false` en prod)
- Frontend : http://localhost:3000
- PostgreSQL : accessible uniquement depuis le réseau interne Compose (pas de port publié vers l'hôte)

Les migrations Alembic sont appliquées automatiquement au démarrage du conteneur backend (`entrypoint.sh`).

**Développement local avec la base de données déjà existante** (port `5434`, non gérée par Compose) : créer un `docker-compose.dev.yml` local (non versionné, voir `.gitignore`) qui omet le service `db` et pointe `DATABASE_URL` vers `host.docker.internal:5434` — voir `spec-final.md` § Configuration environnement pour le détail dev/prod.

## Démarrage manuel (sans Docker)

### Base de données

Démarrer une instance PostgreSQL locale sur le port `5434`, base `reach_my_goals`, utilisateur/mot de passe `postgres`/`postgres` (ou adapter `DATABASE_URL` dans `backend/.env`).

### Backend

```bash
cd backend
cp .env.example .env   # adapter les valeurs si besoin
uv sync                 # installe les dépendances dans .venv
uv run alembic upgrade head   # applique les migrations
uv run uvicorn app.main:app --reload
```

Backend disponible sur http://localhost:8000.

### Frontend

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Frontend disponible sur http://localhost:3000.

## Variables d'environnement

### Backend (`backend/.env`)

| Variable                                    | Description                                                           |
| ------------------------------------------- | --------------------------------------------------------------------- |
| `DATABASE_URL`                              | URL de connexion PostgreSQL (async)                                   |
| `JWT_SECRET`                                | Secret de signature JWT — générer une valeur aléatoire ≥32 caractères |
| `JWT_EXPIRE_MINUTES` / `JWT_REFRESH_DAYS`   | Durées de vie des tokens                                              |
| `ALLOWED_ORIGINS`                           | Origines CORS autorisées                                              |
| `ENRICHMENT_API_URL` / `ENRICHMENT_API_KEY` | API tierce d'enrichissement des dirigeants (SIREN/SIRET)              |
| `CSV_ASYNC_THRESHOLD_ROWS`                  | Seuil de lignes CSV au-delà duquel l'import passe en asynchrone       |

Voir `backend/.env.example` pour la liste complète avec valeurs par défaut.

### Frontend (`frontend/.env.local`)

| Variable              | Description                              |
| --------------------- | ---------------------------------------- |
| `NEXT_PUBLIC_API_URL` | URL du backend consommée par le frontend |

## Tests

### Backend

```bash
cd backend
cp .env.test.example .env.test   # adapter si besoin
uv run pytest
```

Couverture minimale requise : 80% (`--cov-fail-under=80`, configuré dans `pyproject.toml`).

### Frontend

```bash
cd frontend
npm run typecheck
npm run lint
```

## Compte administrateur

Aucune auto-inscription n'est possible (FR-001) : il faut un premier compte Admin pour pouvoir ensuite créer les autres comptes via l'application. Un script de bootstrap le crée en réutilisant le hashing de mot de passe de l'application (`app/cli.py`, Argon2 via `pwdlib`) — le mot de passe est saisi de façon interactive, jamais en argument de commande ni en dur :

```bash
# Docker (prod ou dev)
docker compose exec backend python -m app.cli --email admin@example.com --name Admin

# Sans Docker
cd backend && uv run python -m app.cli --email admin@example.com --name Admin
```

Idempotent : relancer la commande avec un email déjà existant n'a aucun effet (pas de doublon, pas d'écrasement du mot de passe).

## Structure du projet

```
backend/          API FastAPI (routes, services, modèles SQLAlchemy, migrations Alembic)
frontend/          Application Next.js (App Router)
spec-final.md       Spécification fonctionnelle de référence
screens-final.md    Description des écrans de référence
CODEBASE.md         Carte du projet pour assistants IA (modules, flux métier, patterns)
FILE_LINKS.md        Cartographie des liens entre fichiers (impacts d'une modification)
EXTENSION_API.md    Contrat d'API pour l'extension Chrome (hors périmètre de ce dépôt)
docker-compose.yml  Orchestration backend + frontend + PostgreSQL
```

## Contribuer

1. Partir de `spec-final.md` / `screens-final.md` pour tout nouveau comportement — ne pas coder sans exigence formalisée.
2. Avant de modifier un fichier existant, consulter `FILE_LINKS.md` pour repérer les impacts indirects (route ↔ page frontend, enum dupliqué, table partagée).
3. Respecter les conventions déjà en place (voir `CODEBASE.md` § Patterns à respecter) : routes = orchestration uniquement, erreurs typées (`AppError` et dérivées) plutôt que `HTTPException`, toute config sensible en variable d'environnement.
4. Lancer les tests backend (`uv run pytest`, couverture ≥ 80%) et `npm run typecheck` / `npm run lint` côté frontend avant de proposer un changement.
