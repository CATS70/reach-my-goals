# Carte du projet — Reach My Goals (CRM)

## Architecture en une phrase
API FastAPI (PostgreSQL, SQLAlchemy async) + frontend Next.js exposant un CRM interne : fiches entreprises/dirigeants enrichies via une API tierce (SIREN/SIRET), capture de contenu web via une extension Chrome externe, import CSV en masse avec modèles de mapping réutilisables, tâches/objectifs, tableaux de bord agrégés, RBAC à deux rôles (Utilisateur/Admin) avec isolation par propriétaire.

Le contrat fonctionnel de référence est `spec-final.md` (exigences FR/NFR/AC/EC) et `screens-final.md` (écrans).

## Modules principaux — Backend (`backend/app/`)

| Module | Rôle | Fichiers clés |
|---|---|---|
| `api/` | Routes HTTP — orchestration + vérification d'ownership, délègue toute la logique aux services | `entreprises.py`, `taches.py`, `objectifs.py`, `extension.py`, `imports.py` |
| `services/` | Logique métier — requêtes DB, règles d'autorisation, appels externes | `entreprise_service.py`, `csv_import_service.py`, `auth_service.py` |
| `models/` | Tables SQLAlchemy (déclaratif, `Base`/`TimestampMixin` dans `base.py`) | `user.py`, `entreprise.py`, `dirigeant.py`, `note.py`, `tache.py`, `objectif.py`, `modele_import.py`, `import_job.py`, `import_row_error.py` |
| `schemas/` | Contrats Pydantic entrée/sortie (Create/Update/Response) | un fichier par entité + `pagination.py` (enveloppe générique) |
| `domain/enums/` | Enums métier partagés modèles ↔ schémas ↔ frontend | `user_role.py`, `statut.py`, `priorite.py`, `target_type.py`, `import_status.py`, `tranche_effectif.py` |
| `core/` | Configuration transversale | `settings.py` (BaseSettings), `exceptions.py` (AppError et dérivées), `limiter.py` (slowapi), `logging.py` (masquage champs sensibles) |
| `api/deps.py` | Dépendances FastAPI : `DB`, `CurrentUser`, `AdminUser`, `require_role()` | — |
| `db.py` | Engine async + session factory (`get_db`) | — |
| `main.py` | Assemblage de l'app : CORS, headers sécurité (`secure`), rate limiting, exception handlers, montage des routers | — |

## Modules principaux — Frontend (`frontend/`)

| Module | Rôle | Fichiers clés |
|---|---|---|
| `app/login/` | Écran de connexion (hors layout applicatif) | `page.tsx` |
| `app/(app)/` | Toutes les pages authentifiées, enveloppées par `AppShell` | `layout.tsx`, `page.tsx` (dashboard) |
| `app/(app)/entreprises/` | Liste, fiche (création/édition), import CSV | `page.tsx`, `[id]/page.tsx`, `import/page.tsx` |
| `app/(app)/dirigeants/[id]/` | Fiche dirigeant | `page.tsx` |
| `app/(app)/taches/`, `app/(app)/objectifs/` | Listes + panneaux de création/édition | `page.tsx`, `objectifs/[id]/page.tsx` |
| `app/(app)/admin/utilisateurs/` | Gestion des comptes + transfert de propriété (Admin) | `page.tsx` |
| `components/features/` | Composants métier partagés | `AppShell.tsx` (nav + auth guard), `DashboardWidget.tsx`, `NotesList.tsx` |
| `components/ui/` | Composants génériques réutilisables | `Button.tsx`, `Field.tsx`, `Pagination.tsx`, `SortableHeader.tsx`, `StatusBadge.tsx` |
| `lib/` | Client HTTP, auth, config, types partagés avec le backend | `api.ts`, `auth-context.tsx`, `config.ts`, `types.ts`, `tranche-effectif.ts` |

## Entités et relations

```
User (Utilisateur/Admin)
 ├─ owns → Entreprise (owner_id)
 ├─ owns → Tache (owner_id)
 ├─ owns → Objectif (owner_id)
 ├─ created_by → Note, ModeleImport, ImportJob
 └─ last_target_type/last_target_id → cible active pour l'extension Chrome (FR-012)

Entreprise
 ├─ 1─N → Dirigeant (entreprise_id, unique (entreprise_id, nom))
 ├─ 0─N → Tache (entreprise_id, optionnel)
 └─ notes via Note (cible_type=entreprise, cible_id=Entreprise.id)

Dirigeant
 └─ notes via Note (cible_type=dirigeant, cible_id=Dirigeant.id)

Objectif
 └─ 1─N → Tache (objectif_id, optionnel)

Note : cible polymorphe (TargetType.ENTREPRISE | DIRIGEANT), pas de FK — cible_id résolu par cible_type
ImportJob → 1─N ImportRowError (import_job_id)
ModeleImport : indépendant, mapping_colonnes (JSON) réutilisable par tous les utilisateurs
```

## Flux métier critiques

**Enrichissement des dirigeants (FR-008 à FR-011)**
1. `POST /entreprises/{id}/refresh-dirigeants` → `entreprise_service.refresh_dirigeants`
2. Appel `_call_enrichment_api` (URL/clé via `settings.enrichment_api_url/_key`), retry avec backoff exponentiel (`enrichment_api_retry_attempts`, défaut 3)
3. Dédoublonnage par nom exact au sein de l'entreprise avant création des `Dirigeant`
4. Échec définitif → `EnrichmentApiError` (502), fiche entreprise inchangée

**Extension Chrome (FR-012 à FR-016, API uniquement — l'extension elle-même est hors périmètre)**
1. `POST /extension/active-target` (authentifié) enregistre `last_target_type`/`last_target_id` sur le `User` courant
2. L'extension appelle ensuite `POST /extension/content` avec le même JWT
3. `extension_service.receive_extension_content` crée une `Note` sur la dernière cible enregistrée ; 401 si aucune cible active (FR-015)

**Import CSV en masse (FR-027 à FR-033)**
1. Upload + mapping colonnes (modèle existant ou manuel) → `POST /imports/entreprises` (multipart)
2. `csv_import_service.start_import` : comptage rapide des lignes → traitement synchrone si sous `csv_async_threshold_rows`, sinon `BackgroundTasks` avec une session DB dédiée (`_process_import_in_background`)
3. Par ligne : mapping puis validation Pydantic (`EntrepriseCreate`) puis vérification unicité SIREN/SIRET ; échec → `ImportRowError` horodaté, la ligne existante n'est jamais modifiée (FR-031)
4. Commit par lot de `BATCH_SIZE=500` lignes ; `ImportJob` mis à jour avec le résumé final

**RBAC et isolation par propriétaire (FR-003 à FR-005)**
- Toute entité possédée (Entreprise, Tache, Objectif) porte `owner_id`
- `services/authorization.check_owner_or_admin` : lève `ForbiddenError` (403) si `current_user` n'est ni le propriétaire ni Admin
- Les listes (`list_entreprises`, `list_taches`, `list_objectifs`) filtrent automatiquement par `owner_id` sauf pour un Admin
- Transfert de propriété (FR-005) : `user_service.transfer_ownership` ne modifie que les entités explicitement sélectionnées et appartenant déjà à l'utilisateur source (EC-006)

**Tableaux de bord (FR-022 à FR-026)**
- `dashboard_service.get_dashboard` agrège `Tache`/`Objectif` par `statut` et par `priorite` (GROUP BY), filtré par `owner_id` sauf si `all_users=true` et rôle Admin

## Patterns à respecter

- Routes (`api/`) : orchestration uniquement — récupèrent l'entité (`get_xxx_or_404`), vérifient l'ownership (`check_owner_or_admin` / `check_ownership`), délèguent au service. Aucune requête SQL directe dans une route.
- Services : retournent des objets métier ou lèvent une sous-classe de `AppError` (`NotFoundError`, `ConflictError`, `ForbiddenError`, `UnauthorizedError`, `ValidationFailedError`) — jamais de `HTTPException` sauf dans `api/imports.py` (validation de requête multipart avant transformation en schéma).
- Pagination : toute liste utilise `PaginationParams` (page/size/sort_by/sort_order) et retourne `PaginatedResponse[T]` avec `pages` calculé.
- Enums métier (`domain/enums/`) : source de vérité unique, dupliqués manuellement côté frontend (`lib/types.ts`) — toute modification doit être répercutée des deux côtés.
- Config : toute valeur d'environnement dans `core/settings.py` (`BaseSettings`, `.env`), jamais de valeur en dur (NFR-003 pour l'API d'enrichissement en particulier).
- Sécurité : mots de passe hashés (pwdlib/Argon2), JWT access (courte durée) + refresh (cookie httpOnly), rate limiting sur `/auth/login` (slowapi), en-têtes sécurité (`secure`), logs avec masquage des champs sensibles (`core/logging.py`).
- Suppression en cascade manuelle : `delete_entreprise` supprime dirigeants + notes liées et dé-rattache les tâches ; `delete_objectif` dé-rattache les tâches sans les supprimer — pas de `ON DELETE CASCADE` déclaratif, la logique vit dans les services.
- Frontend : chaque page `(app)/**/page.tsx` est un composant client (`"use client"`) qui appelle `useAuth().fetcher` (client HTTP authentifié avec redirection automatique sur 401).

## Variables d'environnement requises

### Backend (`backend/.env`, voir `backend/.env.example`)

| Variable | Type | Requis | Usage |
|---|---|---|---|
| `DATABASE_URL` | str | oui | Connexion PostgreSQL async (`postgresql+asyncpg://...`) |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | int | non (5/10) | Pool de connexions SQLAlchemy |
| `JWT_SECRET` | str | oui | Signature des JWT — ≥32 caractères en production |
| `JWT_ALGORITHM` | str | non (HS256) | Algorithme JWT |
| `JWT_EXPIRE_MINUTES` / `JWT_REFRESH_DAYS` | int | non (60/30) | Durées de vie access/refresh token |
| `COOKIE_SECURE` / `COOKIE_SAMESITE` | bool/str | non (false/lax) | Attributs du cookie refresh_token httpOnly |
| `ALLOWED_ORIGINS` | list[str] | non | Origines CORS autorisées |
| `ENRICHMENT_API_URL` / `ENRICHMENT_API_KEY` | str | oui | API tierce d'enrichissement des dirigeants (NFR-003, jamais en dur) |
| `ENRICHMENT_API_RETRY_ATTEMPTS` / `ENRICHMENT_API_TIMEOUT_SECONDS` | int/float | non (3/10.0) | Réessai automatique (FR-010) |
| `CSV_ASYNC_THRESHOLD_ROWS` | int | non (2000) | Seuil lignes CSV → traitement en tâche de fond |
| `MAX_UPLOAD_SIZE_BYTES` | int | non (5 000 000) | Taille max du fichier d'import |
| `APP_NAME` / `APP_VERSION` / `DEBUG` | str/str/bool | non | Métadonnées app, active `/docs` et l'écho SQL si `DEBUG=true` |

### Frontend (`frontend/.env.local`, voir `.env.local.example`)

| Variable | Type | Requis | Usage |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | str | non (`http://localhost:8000`) | URL du backend consommée par `lib/api.ts` |
| `NEXT_PUBLIC_APP_NAME` | str | non (`Reach My Goals`) | Titre affiché dans le layout |

## Stack et outillage

- Backend : Python 3.11+, FastAPI, SQLAlchemy 2.0 async + asyncpg, Alembic, PyJWT, pwdlib (Argon2), slowapi (rate limit), `secure` (en-têtes HTTP), pytest + pytest-cov (couverture minimale 80%), Ruff.
- Frontend : Next.js 16 (App Router), React 19, TypeScript strict, Tailwind CSS.
- Tests backend dans `backend/tests/` (un fichier par domaine : `test_auth.py`, `test_entreprises.py`, `test_imports.py`, etc.), fixtures dans `conftest.py`.
