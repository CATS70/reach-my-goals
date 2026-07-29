# Cartographie des liens — Reach My Goals (CRM)

## Liens directs — Backend

| Fichier source | Fichier cible | Nature du lien |
|---|---|---|
| `app/main.py` | `app/api/*.py` (tous les routers) | monte chaque router (`include_router`) |
| `app/main.py` | `app/core/settings.py`, `app/core/limiter.py`, `app/core/logging.py`, `app/core/exceptions.py` | configuration CORS, rate limit, logging, gestion d'erreurs globale |
| `app/api/deps.py` | `app/db.py` (`get_db`) | dépendance `DB` |
| `app/api/deps.py` | `app/services/auth_service.py` (`decode_token`) | résout `CurrentUser` depuis le JWT |
| `app/api/deps.py` | `app/services/auth_service.py` (`decode_context_token`), `app/schemas/extension.py` (`ContextTokenClaims`) | résout `ContextToken`, dépendance dédiée pour `POST /extension/content` (FR-052, FR-055) |
| `app/services/auth_service.py` (`create_context_token`, `decode_context_token`) | `app/schemas/extension.py` (`ContextTokenClaims`), `app/domain/enums/target_type.py` | JWT de contexte, distinct des JWT de session (claim `type="extension_context"`) |
| `app/api/deps.py` | `app/models/user.py` | charge le `User` courant |
| `app/api/auth.py` | `app/services/auth_service.py` | login, refresh, logout |
| `app/api/users.py` | `app/services/user_service.py` | CRUD comptes + transfert de propriété |
| `app/api/entreprises.py` | `app/services/entreprise_service.py`, `app/services/dirigeant_service.py`, `app/services/note_service.py` | CRUD entreprise, dirigeants liés, notes, enrichissement |
| `app/api/dirigeants.py` | `app/services/dirigeant_service.py`, `app/services/entreprise_service.py` (check_ownership), `app/services/note_service.py` | CRUD dirigeant + notes + liste paginée/triée/filtrée (`GET /dirigeants/`, FR-059, FR-060) |
| `app/api/notes.py` | `app/services/note_service.py` (`get_note_or_404`, `update_note`, `delete_note`), `app/services/entreprise_service.py`/`dirigeant_service.py` (`check_ownership`) | `PATCH`/`DELETE /notes/{id}` — réservé au créateur (`created_by_id`) **et** à la condition qu'il ait toujours accès à la fiche cible (FR-057, FR-058, EC-015) ; sinon 403 même pour le créateur — un Admin passe toujours |
| `app/api/extension.py` | `app/services/extension_service.py` | génération du JWT de contexte + réception du contenu (FR-050 à FR-055) |
| `app/api/taches.py` | `app/services/tache_service.py`, `app/services/authorization.py` | CRUD tâches |
| `app/api/objectifs.py` | `app/services/objectif_service.py`, `app/services/authorization.py` | CRUD objectifs |
| `app/api/listes.py` | `app/services/liste_service.py`, `app/services/entreprise_service.py`, `app/services/dirigeant_service.py` (`_check_target_access`), `app/services/objectif_service.py` (ownership de l'objectif cible) | CRUD listes, ajout/retrait d'éléments (entreprise/dirigeant), duplication vers un objectif (FR-065 à FR-074) |
| `app/services/liste_service.py` | `app/models/liste.py`, `app/models/liste_item.py`, `app/models/entreprise.py`, `app/models/dirigeant.py`, `app/models/objectif.py` | jointures externes pour résoudre `objectif_titre`, `cible_nom` et `activite` (alias `DirigeantEntreprise` pour l'entreprise du dirigeant, FR-074), sous-requête corrélée pour le compteur d'éléments (`nb_elements`, triable comme les autres colonnes, FR-036) |
| `app/api/listes.py` (`_check_target_access`, `add_liste_item`) | `app/models/entreprise.py` (`activite`) | résout aussi `activite` à la création d'un élément (pas seulement à la lecture, FR-074) — `Dirigeant.entreprise_id` étant une FK obligatoire unique, l'activité d'un dirigeant est toujours celle de sa seule entreprise, jamais ambiguë |
| `app/models/liste_item.py` (`cible_type`, `cible_id`) | `app/models/note.py` (même pattern), `app/domain/enums/target_type.py` | cible polymorphe sans FK déclarée, réutilise l'enum `TargetType` déjà créé par la migration Notes — cohérence garantie applicativement (`liste_service.py`), pas par la base |
| `app/api/dashboard.py` | `app/services/dashboard_service.py` | agrégats tâches/objectifs |
| `app/api/imports.py` | `app/services/csv_import_service.py` | modèles de mapping + jobs d'import |
| `app/api/imports.py` (`/dirigeants`) | `app/services/dirigeant_enrichment_service.py` | enrichissement en masse des dirigeants (FR-044 à FR-046) |
| `app/services/dirigeant_enrichment_service.py` | `app/services/entreprise_service.py` (`refresh_dirigeants`, `EnrichmentApiError`) | réutilise l'appel API tierce et le dédoublonnage entreprise par entreprise (FR-008 à FR-011) |
| `app/services/dirigeant_enrichment_service.py` | `app/models/enrichment_job.py`, `app/models/enrichment_job_error.py`, `app/models/entreprise.py`, `app/models/dirigeant.py` | sélection des entreprises sans dirigeant, suivi du job |
| `app/services/dirigeant_enrichment_service.py` | `app/db.py` (`async_session_factory`) | session dédiée pour le traitement en tâche de fond |
| `app/services/entreprise_service.py` | `app/models/entreprise.py`, `app/models/dirigeant.py`, `app/models/note.py`, `app/models/tache.py`, `app/models/liste_item.py` | requêtes et suppression en cascade manuelle (dirigeants, notes, éléments de liste — FR-069 — puis dé-rattachement des tâches) |
| `app/services/entreprise_service.py` | `app/core/settings.py` (`enrichment_api_url/_key/_retry_attempts`) | appel API tierce d'enrichissement — Recherche d'entreprises, recherche-entreprises.api.gouv.fr (FR-008, NFR-003) |
| `app/services/entreprise_service.py` (`_call_enrichment_api` → `_resolve_personne_morale` → `_fetch_raw_dirigeants`) | lui-même (récursion interne, un seul niveau) | résolution des personnes physiques derrière une personne morale dirigeante (FR-048, FR-049) ; best-effort, n'interrompt pas la récursion principale en cas d'échec réseau |
| `app/services/dirigeant_service.py` | `app/models/dirigeant.py`, `app/models/note.py`, `app/models/liste_item.py` | CRUD + suppression des notes et des éléments de liste liés (FR-069) |
| `app/services/dirigeant_service.py` (`list_dirigeants`) | `app/models/entreprise.py` (jointure `Entreprise.nom`), `app/schemas/dirigeant.py` (`DirigeantFilters`, `DirigeantListItem`) | vue liste des dirigeants toutes entreprises confondues, restreinte owner/Admin comme la liste entreprises (FR-059, FR-060) |
| `app/services/extension_service.py` | `app/services/auth_service.py` (`create_context_token`) | génération du JWT de contexte (FR-050 à FR-052) |
| `app/services/extension_service.py` | `app/services/entreprise_service.py` (`get_entreprise_or_404`, `check_ownership`), `app/services/dirigeant_service.py` (`get_dirigeant_or_404`) | vérifie l'accès (FR-003) à la génération du token, et l'existence de la fiche à la réception du contenu (FR-055, EC-013) |
| `app/services/extension_service.py` | `app/services/note_service.py` (`create_note`) | création de la note d'origine "extension" avec `url_source` (FR-054) |
| `app/schemas/extension.py` (`ExtensionContentRequest.url_source`) | `frontend/components/features/NotesList.tsx` (`isSafeUrl`, rendu `href`) | `url_source` restreint aux schémas http(s) côté backend (422 sinon, EC-016) ; garde défensive identique côté frontend avant rendu en lien cliquable — anti-XSS via URI `javascript:` |
| `app/services/note_service.py` | `app/models/note.py`, `app/domain/enums/note_origine.py` | notes horodatées polymorphes, origine manuel/extension ; création manuelle (FR-056), modification/suppression par le créateur (FR-057, FR-058) |
| `app/api/entreprises.py` (`POST /entreprises/{id}/notes`), `app/api/dirigeants.py` (`POST /dirigeants/{id}/notes`) | `app/services/note_service.py` (`create_note`) | création manuelle de note, réutilise la même fonction que l'extension (FR-056) — vérifie l'ownership de la fiche cible avant création |
| `app/services/tache_service.py` | `app/models/tache.py` | CRUD tâches |
| `app/services/objectif_service.py` | `app/models/objectif.py`, `app/models/tache.py`, `app/models/liste.py` | CRUD objectifs + dé-rattachement des tâches et des listes (`objectif_id = NULL`, pas de suppression) |
| `app/services/dashboard_service.py` | `app/models/tache.py`, `app/models/objectif.py` | agrégats GROUP BY statut/priorité |
| `app/services/dashboard_service.py` | `app/models/entreprise.py`, `app/domain/enums/tranche_effectif.py` | regroupement entreprises par tranche d'effectif puis activité (FR-038, FR-039) |
| `app/api/entreprises.py` | `app/schemas/entreprise.py` (`EntrepriseFilters.tranche_effectif_vide/activite_vide`) | filtres "valeur absente" utilisés par le drill-down du tableau de bord (FR-039) |
| `app/api/entreprises.py` (`GET /entreprises/export`) | `app/services/entreprise_service.py` (`list_all_entreprises_for_export`, `build_entreprises_csv`), `app/services/dirigeant_service.py` (`list_dirigeants_for_entreprises`) | export CSV entreprises + dirigeants (FR-042, FR-043) |
| `app/api/entreprises.py` (`GET /entreprises/export-dirigeants`) | `app/services/entreprise_service.py` (`list_all_entreprises_for_export`), `app/services/dirigeant_service.py` (`list_dirigeants_for_entreprises`, `build_dirigeants_csv`) | export CSV dirigeants, 2 formats (FR-047) — réutilise entièrement la sélection filtrée de l'export entreprises |
| `app/services/csv_import_service.py` | `app/models/import_job.py`, `app/models/import_row_error.py`, `app/models/modele_import.py`, `app/models/entreprise.py`, `app/schemas/entreprise.py` (`EntrepriseCreate`) | parsing CSV, validation ligne à ligne, persistance |
| `app/services/csv_import_service.py` | `app/db.py` (`async_session_factory`) | session dédiée pour le traitement en tâche de fond |
| `app/services/user_service.py` | `app/models/user.py`, `app/models/entreprise.py`, `app/models/tache.py`, `app/models/objectif.py` | transfert de propriété multi-entités (FR-005) |
| `app/services/authorization.py` | `app/models/user.py` | vérification propriétaire/Admin, utilisée par plusieurs services |
| tous les `app/models/*.py` | `app/models/base.py` (`Base`, `TimestampMixin`) | déclaratif SQLAlchemy commun |
| tous les `app/models/*.py` | `app/domain/enums/*.py` | colonnes typées par enum |
| tous les `app/schemas/*.py` | `app/domain/enums/*.py` | validation Pydantic par enum |
| `backend/migrations/versions/*.py` | `app/models/*.py` | migrations Alembic générées depuis les modèles |
| `app/models/enrichment_job_error.py` (`enrichment_job_id`) | `app/models/enrichment_job.py` | FK vers le job parent |
| `app/models/enrichment_job.py`, `app/models/import_job.py` | `app/domain/enums/import_status.py` | enum de statut partagé entre les deux types de job (PENDING/PROCESSING/DONE/FAILED) |

## Liens directs — Frontend

| Fichier source | Fichier cible | Nature du lien |
|---|---|---|
| `app/layout.tsx` | `lib/auth-context.tsx` (`AuthProvider`) | fournit le contexte d'auth à toute l'app |
| `app/(app)/layout.tsx` | `components/features/AppShell.tsx` | layout commun (nav + guard) |
| `components/features/AppShell.tsx` | `lib/auth-context.tsx` (`useAuth`) | garde d'authentification, affichage rôle |
| toutes les pages `app/(app)/**/page.tsx` | `lib/auth-context.tsx` (`useAuth().fetcher`) | tous les appels API authentifiés |
| `lib/auth-context.tsx` | `lib/api.ts` (`apiFetch`) | requêtes HTTP bas niveau + gestion 401 |
| `lib/api.ts` | `lib/config.ts` | URL du backend |
| toutes les pages `app/(app)/**/page.tsx` | `lib/types.ts` | types partagés (Entreprise, Tache, Objectif, …) |
| `app/(app)/entreprises/page.tsx`, `app/(app)/entreprises/[id]/page.tsx` | `lib/tranche-effectif.ts` | liste fermée des tranches d'effectif |
| pages liste (`entreprises`, `taches`, `objectifs`, `admin/utilisateurs`) | `components/ui/Pagination.tsx`, `components/ui/SortableHeader.tsx` | pagination et tri partagés |
| `app/(app)/entreprises/[id]/page.tsx`, `app/(app)/dirigeants/[id]/page.tsx` | `components/features/NotesList.tsx` | affichage + création/modification/suppression des notes horodatées (props `targetType`/`targetId`/`onChange`, FR-056 à FR-058) |
| `app/(app)/dirigeants/page.tsx` | `components/ui/Pagination.tsx`, `components/ui/SortableHeader.tsx`, `lib/types.ts` (`DirigeantListItem`) | vue liste des dirigeants, tri/filtre par colonne (FR-059 à FR-061) |
| `app/(app)/page.tsx` (dashboard) | `components/features/DashboardWidget.tsx` | 4 widgets statut/priorité |
| `app/(app)/page.tsx` (dashboard) | `components/features/EntrepriseBreakdownWidget.tsx` | widget entreprises par tranche d'effectif/activité (FR-038) |
| `app/(app)/entreprises/page.tsx` | `lib/types.ts` (`EnrichmentJob`, `EnrichmentJobError`) | types du rapport d'enrichissement en masse (FR-044 à FR-046) |
| `app/(app)/entreprises/[id]/page.tsx`, `app/(app)/dirigeants/[id]/page.tsx` | `lib/chrome-extension.ts` (`sendContextTokenToExtension`) | transmission du JWT de contexte à l'extension par message (FR-053) |
| `lib/chrome-extension.ts` | `lib/config.ts` (`extensionId`) | id de l'extension destinataire du message (`NEXT_PUBLIC_EXTENSION_ID`) |
| `components/features/EntrepriseBreakdownWidget.tsx` | `lib/types.ts` (`EntrepriseTrancheGroup`, `EntrepriseActiviteCount`) | types du regroupement |
| `app/(app)/taches/page.tsx`, `app/(app)/objectifs/[id]/page.tsx` | `components/ui/StatusBadge.tsx` | badge de statut coloré |
| toutes les pages avec formulaire | `components/ui/Field.tsx` (`TextField`/`SelectField`), `components/ui/Button.tsx` | champs et boutons partagés |

## Liens indirects

| Fichier A | Fichier B | Nature du lien |
|---|---|---|
| `app/api/auth.py` (`POST /auth/login`, `/auth/refresh`, `/auth/logout`, `GET /auth/me`) | `frontend/lib/auth-context.tsx` | contrat d'authentification consommé par le frontend |
| `app/api/entreprises.py` (`GET/POST/PATCH/DELETE /entreprises`) | `frontend/app/(app)/entreprises/page.tsx`, `frontend/app/(app)/entreprises/[id]/page.tsx`, `frontend/components/features/EntreprisePickerModal.tsx` (`GET /entreprises` — recherche/tri/pagination), `frontend/app/(app)/taches/page.tsx` (`GET /entreprises/{id}` pour résoudre le nom de l'entreprise déjà rattachée à l'édition), `frontend/app/(app)/dirigeants/[id]/page.tsx` (`GET /entreprises/{id}` pour l'adresse utilisée par le bouton "Créer un rendez-vous", FR-076) | route consommée par les pages liste/fiche, et par le sélecteur d'entreprise du formulaire Tâche |
| `app/api/entreprises.py` (`GET /entreprises/export`) | `frontend/app/(app)/entreprises/page.tsx` (`handleExport`), `frontend/lib/api.ts` (`apiFetch` avec `responseType: "blob"`) | export CSV — mêmes paramètres de filtre/tri que la liste, réutilisés via `buildFilterParams` (FR-042) |
| `app/api/entreprises.py` (`GET /entreprises/export-dirigeants`) | `frontend/app/(app)/entreprises/page.tsx` (`handleExportDirigeants`, boutons "Exporter les dirigeants (complet)"/"(nom/entreprise)") | export CSV dirigeants — même `buildFilterParams`, paramètre `complete` ajouté pour choisir le format (FR-047) |
| `app/api/entreprises.py` (`POST /entreprises/{id}/refresh-dirigeants`) | `frontend/app/(app)/entreprises/[id]/page.tsx` (`handleRefreshDirigeants`) | bouton "Récupérer les dirigeants" |
| `app/api/dirigeants.py` | `frontend/app/(app)/dirigeants/[id]/page.tsx` | route consommée par la fiche dirigeant |
| `app/api/extension.py` (`POST /extension/context-token`) | `frontend/app/(app)/entreprises/[id]/page.tsx`, `frontend/app/(app)/dirigeants/[id]/page.tsx` (`handleFetchSupplementaryInfo`) | génère le JWT de contexte avant ouverture de l'onglet externe (FR-050 à FR-053) — l'extension Chrome elle-même consomme ensuite `POST /extension/content` avec ce JWT, hors périmètre du dépôt (contrat documenté dans `EXTENSION_API.md`) |
| `app/api/taches.py` | `frontend/app/(app)/taches/page.tsx`, `frontend/app/(app)/entreprises/[id]/page.tsx` (liste des tâches liées), `frontend/app/(app)/objectifs/[id]/page.tsx` (tâches rattachées) | même endpoint `/taches/` consommé par 3 pages via des filtres différents (`entreprise_id`, `objectif_id`) |
| `app/api/objectifs.py` | `frontend/app/(app)/objectifs/page.tsx`, `frontend/app/(app)/objectifs/[id]/page.tsx`, `frontend/app/(app)/taches/page.tsx` (sélecteur objectif) | route consommée par plusieurs pages |
| `app/api/listes.py` (`GET/POST/PATCH/DELETE /listes`, `POST /listes/{id}/duplicate`) | `frontend/app/(app)/listes/page.tsx`, `frontend/app/(app)/listes/[id]/page.tsx` | route consommée par les pages liste/fiche liste |
| `app/api/listes.py` (`GET /listes`, `POST /listes`, `POST /listes/{id}/items`) | `frontend/components/features/ListePickerModal.tsx` | modale de sélection/création de liste — recherche/tri/pagination comme `EntreprisePickerModal`, plus un bloc création à la volée (FR-067, FR-068) ; erreur 409 affichée telle quelle si l'élément est déjà dans la liste choisie (FR-069) |
| `frontend/components/features/ListePickerModal.tsx` | `frontend/app/(app)/entreprises/[id]/page.tsx`, `frontend/app/(app)/dirigeants/[id]/page.tsx` (bouton "Ajouter à une liste") | composant partagé entre les deux fiches, `cibleType`/`cibleId` en props distinguent l'entreprise du dirigeant |
| `app/api/listes.py` (`GET /listes?objectif_id=`) | `frontend/app/(app)/objectifs/[id]/page.tsx` (section "Listes rattachées"), `frontend/app/(app)/listes/page.tsx` (lien "Voir dans Listes") | même pattern de filtre que `/taches/?objectif_id=` |
| `frontend/lib/useUrlListState.ts` (`useUrlUpdate`) | `frontend/app/(app)/entreprises/page.tsx`, `dirigeants/page.tsx`, `taches/page.tsx`, `objectifs/page.tsx`, `listes/page.tsx` | les 5 écrans à liste triable/filtrable/paginée dérivent leur état (page, tri, filtres) de l'URL via `useSearchParams()` et l'écrivent via `useUrlUpdate()` (`router.replace`, pas de push) — un retour navigateur depuis une fiche retrouve donc la liste dans son dernier état ; les largeurs de colonnes (`/entreprises`) restent un `useState` local, non persistées |
| `frontend/lib/googleCalendar.ts` (`openGoogleCalendarCreate`, `formatAdresseComplete`) | `frontend/app/(app)/entreprises/[id]/page.tsx`, `frontend/app/(app)/dirigeants/[id]/page.tsx` (bouton "Créer un rendez-vous") | FR-076 — aucun backend impliqué : construit une URL `calendar.google.com/calendar/render?action=TEMPLATE` ouverte en nouvel onglet, aucun appel API ni OAuth côté application (voir commentaire en tête du fichier pour le détail des en-têtes `X-Frame-Options` vérifiés qui excluent une intégration en iframe) |
| `frontend/lib/googleCalendar.ts` (`openGoogleCalendarHome`) | `frontend/components/features/AppShell.tsx` (lien sidebar "Calendrier ↗", FR-077) | ouvre calendar.google.com dans un nouvel onglet, pas un écran interne |
| `app/api/dashboard.py` | `frontend/app/(app)/page.tsx` | données des 4 widgets tâches/objectifs + du widget entreprises (FR-038) |
| `components/features/EntrepriseBreakdownWidget.tsx` (liens `tranche_effectif`/`tranche_effectif_vide`/`activite`/`activite_vide`) | `app/api/entreprises.py` (`GET /entreprises`), `frontend/app/(app)/entreprises/page.tsx` | drill-down du tableau de bord entreprises (FR-039) — la page liste lit ces paramètres au chargement via `useSearchParams` pour pré-filtrer |
| `app/api/imports.py` (`/imports/modeles`, `/imports/entreprises`) | `frontend/app/(app)/entreprises/import/page.tsx` | upload, mapping, rapport d'import |
| `app/api/imports.py` (`POST /imports/dirigeants`, `GET /imports/dirigeants/{job_id}`, `GET /imports/dirigeants/{job_id}/errors`) | `frontend/app/(app)/entreprises/page.tsx` (`handleBulkEnrich`) | bouton "Enrichir les dirigeants manquants" — déclenchement puis polling du statut jusqu'à `done`/`failed` (FR-044 à FR-046) |
| `app/api/users.py` (`/admin/users`) | `frontend/app/(app)/admin/utilisateurs/page.tsx` | gestion des comptes + transfert de propriété |
| `app/domain/enums/statut.py`, `priorite.py` | `frontend/lib/types.ts` (`Statut`, `Priorite`) | enum dupliqué — toute valeur ajoutée côté backend doit être répercutée ici |
| `app/domain/enums/user_role.py` | `frontend/lib/types.ts` (`UserRole`) | enum dupliqué, conditionne l'affichage du lien "Utilisateurs" dans `AppShell.tsx` |
| `app/domain/enums/target_type.py` | `frontend/lib/types.ts` (`TargetType`) | enum dupliqué, utilisé par le JWT de contexte et l'affichage des notes |
| `app/domain/enums/note_origine.py` | `frontend/lib/types.ts` (`NoteOrigine`) | enum dupliqué, conditionne l'affichage de `url_source` dans `NotesList.tsx` |
| `app/schemas/entreprise.py` (`EntrepriseResponse`) | `frontend/lib/types.ts` (`Entreprise`) | contrat de donnée dupliqué |
| `app/schemas/tache.py`, `objectif.py`, `dirigeant.py`, `dashboard.py`, `import_job.py`, `note.py`, `liste.py` | `frontend/lib/types.ts` (types correspondants) | contrats de donnée dupliqués |
| `app/schemas/extension.py` (`ContextTokenResponse`) | `frontend/lib/types.ts` (`ContextTokenResponse`) | contrat de donnée dupliqué (FR-052) |
| `app/schemas/dashboard.py` (`EntrepriseTrancheGroup`, `EntrepriseActiviteCount`) | `frontend/lib/types.ts` (types correspondants) | contrat de donnée dupliqué (FR-038) — la valeur `null` porte le sens "Non renseigné" des deux côtés |
| `app/schemas/enrichment_job.py` (`EnrichmentJobResponse`, `EnrichmentJobErrorResponse`) | `frontend/lib/types.ts` (`EnrichmentJob`, `EnrichmentJobError`) | contrat de donnée dupliqué (FR-044 à FR-046) |
| `app/models/entreprise.py` (colonne `owner_id`) | `app/models/tache.py`, `app/models/objectif.py` (colonne `owner_id`) | même convention d'ownership, base du RBAC (`services/authorization.py`) partagée sans appel direct entre services |
| `app/models/note.py` (`cible_type`, `cible_id`) | `app/models/entreprise.py`, `app/models/dirigeant.py` | cible polymorphe sans FK déclarée — la cohérence est garantie applicativement par `note_service.py`, pas par la base |
| `app/services/csv_import_service.py` (`_process_import_in_background`) | `app/db.py` (`async_session_factory`) | tâche de fond FastAPI (`BackgroundTasks`) ouvrant sa propre session, hors du cycle de vie de la requête HTTP |

## Notes de maintenance

- Les enums Python (`app/domain/enums/`) et leurs équivalents TypeScript (`frontend/lib/types.ts`) doivent rester synchronisés manuellement — pas de génération automatique de types.
- `TARGET_FIELDS` dans `frontend/app/(app)/entreprises/import/page.tsx` doit lister exactement les champs acceptés par `EntrepriseCreate` (`app/schemas/entreprise.py`) : toute évolution du schéma entreprise doit être répercutée dans les deux fichiers.
- Rien dans ce dépôt n'implémente l'extension Chrome elle-même (hors périmètre, voir `spec-final.md`) : seuls les endpoints `app/api/extension.py` qu'elle consomme sont livrés — contrat détaillé dans `EXTENSION_API.md`.
- Le JWT de contexte (`app/services/auth_service.create_context_token`/`decode_context_token`) est volontairement **indépendant** du JWT de session utilisateur (`create_access_token`/`decode_token`) : `POST /extension/content` (dépendance `ContextToken`) n'accepte que le premier, jamais le second, même si les deux sont signés avec le même `jwt_secret` — seul le claim `type` les distingue. Toute évolution de l'un des deux flux doit préserver cette étanchéité (NFR-006, privilège minimal).
- `frontend/app/(app)/entreprises/page.tsx` utilise un sentinel local `VIDE_SENTINEL` ("__vide__") pour représenter "tranche d'effectif non renseignée" dans le `<select>` de filtre, distinct de `""` ("aucun filtre") ; toute évolution de ce filtre doit préserver cette distinction, tout comme la case à cocher "Non renseigné" dédiée au filtre `activite` (texte libre, qui ne peut pas utiliser le même sentinel sans risque de collision avec une saisie réelle).
- Dans les 5 pages listées ci-dessus utilisant `useUrlListState.ts`, la fonction `load()` de chargement des données est **volontairement non mémoïsée** (pas de `useCallback`) : ses dépendances sont des valeurs dérivées de `useSearchParams()` à chaque rendu, que la règle ESLint `react-hooks/preserve-manual-memoization` (eslint-config-next 16) refuse de laisser passer dans un `useCallback`/`useMemo` (« this dependency may be mutated later »). Le `useEffect` qui appelle `load()` liste donc les champs primitifs un par un avec `// eslint-disable-next-line react-hooks/exhaustive-deps`, pattern déjà utilisé ailleurs dans le dépôt (`entreprises/[id]/page.tsx`). Toute nouvelle page à liste triable/filtrable doit suivre le même pattern plutôt que d'envelopper `load` dans un `useCallback`.
- Dans `app/api/entreprises.py`, la route `GET /entreprises/export` est déclarée avant `GET /{entreprise_id}` : FastAPI matche les routes dans l'ordre de déclaration, donc `export` serait sinon capturé comme un `entreprise_id` invalide. Toute nouvelle route `GET /entreprises/<segment-litéral>` doit être ajoutée avant la route paramétrée pour la même raison.
- Toute nouvelle table réutilisant un enum Postgres déjà créé par une migration précédente (ex. `ImportStatus`, partagé par `import_jobs` et `enrichment_jobs`) doit déclarer la colonne avec `postgresql.ENUM(..., name=..., create_type=False)` explicitement (pas `sa.Enum` générique, qui ne propage pas fiablement `create_type` lors de l'adaptation au dialecte) — sinon `alembic upgrade` échoue avec `DuplicateObjectError` sur le type déjà existant.
- À l'inverse, un **nouvel** enum Postgres ajouté via `op.add_column` sur une table existante (pas `op.create_table`) ne déclenche PAS automatiquement `CREATE TYPE` — contrairement à la création de table, où SQLAlchemy s'en charge. Il faut appeler explicitement `postgresql.ENUM(...).create(op.get_bind(), checkfirst=True)` avant le `add_column` (et `.drop(...)` dans `downgrade`), sinon `alembic upgrade` échoue avec `UndefinedObjectError` (« le type n'existe pas »). Voir `migrations/versions/0377c8153624_...py` (`NoteOrigine`) pour l'exemple de référence.
- Le suffixe `"*"` ajouté par `entreprise_service._personne_physique_to_dict(..., indirect=True)` (FR-049) fait partie intégrante de la chaîne `Dirigeant.nom` — le frontend n'a besoin d'aucun traitement spécial (`DirigeantResponse`/`frontend/lib/types.ts` restent inchangés), il l'affiche tel quel comme n'importe quel nom.
- L'API "Recherche d'entreprises" distingue les dirigeants `"personne physique"` (`nom`, `prenoms`, `qualite`) des `"personne morale"` (`siren`, `denomination`, `qualite` — sociétés dirigeantes ou commissaires aux comptes). `entreprise_service._is_commissaire_aux_comptes` exclut ces derniers de la récursion FR-048 sur la seule base du texte de `qualite` (contient "commissaire aux comptes", insensible à la casse) — une évolution du vocabulaire de l'API sur ce champ casserait silencieusement cette détection.
