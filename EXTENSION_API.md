# Intégration Extension Chrome — Reach My Goals

Ce document décrit **le contrat d'API exact** que l'extension Chrome doit respecter pour communiquer avec le backend CRM. Le développement de l'extension elle-même (manifest, scripts, UI de confirmation) est **hors périmètre** de ce dépôt (voir `spec-final.md`, section "Hors périmètre") — seule l'API qu'elle consomme est livrée ici. Ce document est la référence pour l'agent qui code l'extension.

> Ce mécanisme (JWT de contexte) remplace un mécanisme antérieur basé sur un état "fiche active" enregistré côté serveur par utilisateur (voir `spec-final.md`, FR-012 à FR-016, marquées "remplacé par FR-050 à FR-055"). Si vous retrouvez une référence à `POST /extension/active-target` quelque part (ancienne documentation, code tiers), elle est **obsolète** : cette route n'existe plus.

## 1. Rôle fonctionnel de l'extension

L'utilisateur, depuis une fiche entreprise ou dirigeant du CRM, clique sur "Récupérer des informations supplémentaires". Cela déclenche, **côté CRM web** (`frontend/app/(app)/entreprises/[id]/page.tsx` et `frontend/app/(app)/dirigeants/[id]/page.tsx`, fonction `handleFetchSupplementaryInfo`) :

1. `POST /extension/context-token` avec `{target_type, target_id}` → le backend vérifie que l'utilisateur a accès à cette fiche (FR-003), puis génère et retourne un **JWT de contexte** signé contenant le type de cible, son id, **son nom**, l'utilisateur émetteur, et une expiration (8h par défaut).
2. Le CRM web transmet ce JWT à l'extension via `chrome.runtime.sendMessage` (`frontend/lib/chrome-extension.ts`, fonction `sendContextTokenToExtension`).
3. Le CRM web ouvre un nouvel onglet de recherche Google (`https://www.google.com/search?q=<nom>`).

À partir de là, l'utilisateur navigue librement (résultats Google, site web de l'entreprise, LinkedIn, etc.). **C'est l'extension qui prend le relais** : elle conserve le JWT de contexte reçu, permet à l'utilisateur de capturer du texte depuis n'importe quelle page visitée, et l'envoie au CRM via `POST /extension/content` accompagné de ce même JWT. Le contenu envoyé est enregistré comme une **note horodatée, d'origine "extension"**, sur la fiche désignée par le JWT — avec l'URL de la page source.

**Le JWT de contexte porte son propre nom lisible** (`nom` dans ses claims) : c'est ce qui permet à l'extension d'afficher à l'utilisateur, avant l'envoi, une confirmation du type *"Ce contenu sera attaché à : Entreprise Dupont"* — le garde-fou contre un envoi vers la mauvaise fiche après un changement d'onglet. C'est la raison d'être de ce mécanisme par rapport à l'ancien (état serveur invisible, voir historique dans `spec-final.md`).

## 2. Base URL et CORS

- Base URL du backend : configurable, valeur par défaut en dev `http://localhost:8000`. Ne jamais coder cette URL en dur dans l'extension — la rendre configurable (options de l'extension ou variable de build).
- CORS (`backend/app/core/settings.py` → `allowed_origins`, appliqué dans `app/main.py`) : liste blanche d'origines, `credentials: true`, méthodes `GET, POST, PATCH, DELETE`, headers `Authorization, Content-Type`.
- **Si l'extension appelle l'API depuis son background/service worker** (Manifest V3) **avec `host_permissions` déclarés** pour l'origine du backend dans le manifest, Chrome ne soumet pas ces requêtes aux règles CORS classiques (contexte privilégié de l'extension) — aucune modification de `ALLOWED_ORIGINS` n'est alors nécessaire.
- **À éviter** : faire l'appel réseau directement depuis un content script injecté dans la page visitée (ex. google.com). Dans ce cas, c'est l'origine de la page qui s'applique aux règles CORS du navigateur, pas celle de l'extension.
- **Pattern recommandé** : le content script capture le texte sélectionné/la page, puis le transmet via `chrome.runtime.sendMessage` au background/service worker, qui fait l'appel HTTP réel vers le CRM. Le JWT de contexte reçu à l'étape 1 (§1) doit être stocké côté background (ex. `chrome.storage.session`) pour être disponible au moment de la capture.

## 3. Le JWT de contexte — ce que l'extension doit savoir

C'est un JWT (HS256) **différent** du JWT de session utilisateur classique du CRM — l'extension n'a jamais besoin de connaître ni de manipuler ce dernier. Claims :

```json
{
  "sub": "5",
  "target_type": "entreprise",
  "target_id": 17,
  "nom": "Entreprise Dupont",
  "exp": 1720612345,
  "type": "extension_context"
}
```

- `sub` : id de l'utilisateur émetteur (sert à l'auteur de la note créée).
- `target_type` : `"entreprise"` ou `"dirigeant"`.
- `target_id` : id de la fiche.
- `nom` : nom de l'entreprise ou du dirigeant — **c'est ce champ que l'extension doit afficher à l'utilisateur avant l'envoi**.
- `exp` : expiration Unix timestamp, 8h après génération par défaut (`EXTENSION_CONTEXT_TOKEN_EXPIRE_HOURS`, configurable côté backend).
- `type` : toujours `"extension_context"` — distingue ce token d'un JWT de session (`"access"`/`"refresh"`), qui serait rejeté s'il était utilisé à la place.

**L'extension n'a pas besoin de décoder ce JWT elle-même pour l'utiliser** (le backend le fait), mais décoder la partie payload (non signée, juste encodée en base64url) est utile pour extraire `nom` et l'afficher sans appel réseau supplémentaire. ⚠️ Ne jamais faire confiance à un JWT décodé sans vérification de signature pour une décision de sécurité — ici, l'usage est uniquement l'affichage d'un rappel, le backend revalide systématiquement la signature à la réception.

**Privilège minimal (NFR-006)** : ce token n'autorise qu'une seule action — attacher du contenu à la fiche qu'il désigne, via `POST /extension/content`. Il n'a accès à aucune autre route de l'API (ni lecture, ni écriture d'autre chose). L'extension n'a donc **jamais besoin d'un token de session utilisateur classique** ni de gérer un flux de login séparé — ce token, généré à chaque clic côté CRM et transmis par message, est auto-suffisant pour toute la durée de vie utile de l'action.

## 4. Endpoints

### 4.1 `POST /extension/context-token`

**Appelé par le CRM web lui-même, pas par l'extension.** Documenté ici pour comprendre le flux complet.

```
POST /extension/context-token
Authorization: Bearer <JWT de session utilisateur, "type": "access">
Content-Type: application/json

{ "target_type": "entreprise" | "dirigeant", "target_id": 123 }
```

Réponse `200` :
```json
{ "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." }
```

Réponse `403` si l'utilisateur n'a pas accès à cette fiche (pas propriétaire, pas Admin — FR-003).
Réponse `404` si la fiche n'existe pas.

### 4.2 `POST /extension/content` — **l'endpoint que l'extension doit appeler**

```
POST /extension/content
Authorization: Bearer <JWT de contexte reçu à l'étape 4.1>
Content-Type: application/json

{
  "contenu": "texte libre capturé par l'extension",
  "url_source": "https://www.exemple.com/page-visitee"
}
```

Réponse `201 Created` :
```json
{
  "id": 42,
  "contenu": "texte libre capturé par l'extension",
  "cible_type": "entreprise",
  "cible_id": 17,
  "origine": "extension",
  "url_source": "https://www.exemple.com/page-visitee",
  "created_by_id": 5,
  "created_at": "2026-07-10T14:32:00+00:00"
}
```

Réponse `401 Unauthorized` — `{"detail": "Invalid or expired context token"}` :
- signature invalide,
- JWT expiré (> 8h après génération),
- JWT d'un autre type (ex. un JWT de session utilisé par erreur à la place du JWT de contexte).

Réponse `404 Not Found` — `{"detail": "..."}` :
- la fiche désignée par `target_id`/`target_type` a été supprimée entre la génération du JWT et l'envoi du contenu (EC-013).

**Dans tous les cas d'erreur, aucune donnée n'est enregistrée.** L'extension doit afficher un message d'erreur explicite à l'utilisateur plutôt que d'échouer silencieusement.

Champs à valider côté extension avant l'envoi :
- `contenu` : chaîne non vide.
- `url_source` : chaîne non vide — toujours disponible normalement (URL de l'onglet actif), à transmettre systématiquement.
- Payload strict : le schéma backend rejette tout champ additionnel avec une erreur 422. N'envoyer que `{"contenu": "...", "url_source": "..."}`.

### 4.3 Endpoint de santé (optionnel, utile pour un diagnostic)

`GET /health` → `{"status": "ok", "database": "ok"}`. Pratique pour que l'extension vérifie que le backend est joignable avant de tenter un appel authentifié (pas d'auth requise).

## 5. Séquence complète (cas nominal)

```
1. Utilisateur connecté sur le CRM web, fiche entreprise #17 ouverte
2. Clic "Récupérer des informations supplémentaires"
   → CRM web : POST /extension/context-token {target_type: "entreprise", target_id: 17}
     (authentifié par le JWT de session courant de l'utilisateur)
   → 200 { token: "<JWT de contexte>" }
   → CRM web : chrome.runtime.sendMessage(extensionId, {type: "reach-my-goals:context-token", token})
   → CRM web : ouvre un nouvel onglet vers https://www.google.com/search?q=...
3. Extension (background) : reçoit le message, stocke le token (ex. chrome.storage.session)
4. Utilisateur navigue (Google → site de l'entreprise → LinkedIn, etc.)
5. Utilisateur sélectionne du texte / déclenche la capture via l'extension
   → Extension : décode le payload du token (non signé), affiche "Ceci sera attaché à :
     Entreprise Dupont — confirmer ?"
   → Extension (background) : POST /extension/content
        Authorization: Bearer <JWT de contexte>
        {contenu: "...", url_source: "<url de l'onglet actif>"}
   → 201 : une Note est créée, rattachée à l'entreprise #17, origine "extension"
6. L'utilisateur revient sur le CRM web, fiche entreprise #17
   → GET /entreprises/17/notes affiche la nouvelle note horodatée avec son URL source
     (NotesList.tsx)
```

## 6. Message page → extension : format exact

Émis par `frontend/lib/chrome-extension.ts` :

```ts
window.chrome.runtime.sendMessage(extensionId, {
  type: "reach-my-goals:context-token",
  token: "<JWT de contexte>",
})
```

`extensionId` vient de `NEXT_PUBLIC_EXTENSION_ID` (frontend, `.env.local`) — à faire correspondre à l'id réel de l'extension une fois publiée/chargée en mode développeur. Si cette variable est vide ou si `chrome.runtime` n'est pas disponible (navigateur non-Chrome, extension non installée), **aucun message n'est envoyé** — ce n'est pas bloquant pour le reste du flux CRM (l'onglet de recherche s'ouvre quand même).

Le manifest de l'extension doit déclarer `externally_connectable` pointant vers l'origine du CRM web pour recevoir ce message :
```json
{
  "externally_connectable": {
    "matches": ["http://localhost:3000/*"]
  }
}
```
(adapter selon l'environnement — dev/prod).

## 7. Ce que l'extension NE doit PAS faire

- Ne pas persister le JWT de contexte au-delà de sa durée de vie utile (8h) dans un stockage durable non chiffré — `chrome.storage.session` (effacé à la fermeture du navigateur) est adapté à sa nature éphémère.
- Ne pas appeler `/extension/context-token` — c'est le rôle du CRM web, pas de l'extension.
- Ne jamais utiliser un JWT de session utilisateur (s'il devait un jour être exposé par erreur) à la place du JWT de contexte pour `/extension/content` — le backend le rejette explicitement (`type` de claim différent).
- Ne pas retenter indéfiniment sur 401/404 — ce ne sont pas des erreurs transitoires : JWT expiré → inviter l'utilisateur à recliquer sur le bouton dans le CRM ; fiche supprimée → informer que la cible n'existe plus.
- Ne pas faire confiance aveuglément au `nom` décodé du JWT pour une décision de sécurité — il sert uniquement à l'affichage d'un rappel utilisateur ; le backend revalide tout à la réception.

## 8. Références dans le dépôt backend

| Fichier | Contenu |
|---|---|
| `backend/app/api/extension.py` | Les 2 routes exactes |
| `backend/app/schemas/extension.py` | `ContextTokenRequest`, `ContextTokenResponse`, `ContextTokenClaims`, `ExtensionContentRequest` |
| `backend/app/schemas/note.py` | `NoteResponse` (forme de la note créée, avec `origine`/`url_source`) |
| `backend/app/services/extension_service.py` | Logique métier (FR-050 à FR-055) |
| `backend/app/services/auth_service.py` | `create_context_token`, `decode_context_token` |
| `backend/app/api/deps.py` | Dépendance `ContextToken` (décodage/validation du JWT de contexte) |
| `backend/app/domain/enums/target_type.py` | Valeurs possibles de `target_type` |
| `backend/app/domain/enums/note_origine.py` | Valeurs possibles de `origine` (`manuel`/`extension`) |
| `frontend/lib/chrome-extension.ts` | `sendContextTokenToExtension` (émission du message page→extension) |
| `spec-final.md` (section "Intégrations externes") | Contrat fonctionnel de référence, FR-050 à FR-055 |
