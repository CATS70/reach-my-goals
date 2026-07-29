# Spec — Reach My Goals (CRM)

## Résumé
CRM permettant à une équipe de gérer des fiches entreprises et leurs dirigeants, des tâches et des objectifs personnels, avec enrichissement automatique des dirigeants via une API tierce (identification par SIREN/SIRET), capture de contenu web additionnel via une extension Chrome externe, import en masse d'entreprises avec modèles de mapping réutilisables, et tableaux de bord de suivi par statut/priorité.

## Exigences fonctionnelles

### Comptes et droits d'accès
- FR-001: Le système DOIT permettre à un utilisateur de rôle Admin de créer un compte utilisateur (nom, email, mot de passe, rôle Utilisateur ou Admin). Aucune auto-inscription n'est possible.
- FR-002: Le système DOIT authentifier les utilisateurs par email/mot de passe (hashé avec bcrypt) et émettre un token de session JWT.
- FR-003: Le système DOIT restreindre l'accès en lecture/écriture à une fiche entreprise, dirigeant, tâche ou objectif au seul utilisateur propriétaire de cette fiche.
- FR-004: Le système DOIT permettre à un utilisateur de rôle Admin de consulter et modifier toutes les fiches, quel que soit leur propriétaire.
- FR-005: Le système DOIT permettre à un utilisateur de rôle Admin de transférer la propriété de tout ou partie des entités (entreprises, dirigeants, tâches, objectifs) d'un utilisateur source vers un utilisateur destinataire.

### Entreprises et dirigeants
- FR-006: Le système DOIT permettre de créer une fiche entreprise avec un champ SIREN ou SIRET obligatoire et unique.
- FR-007: Le système DOIT permettre de créer une fiche dirigeant rattachée à une entreprise existante.
- FR-008: Le système DOIT, via une action sur la fiche entreprise, appeler une API tierce d'enrichissement (URL et clé API définies en variables d'environnement, sans valeur par défaut codée en dur) pour récupérer les dirigeants associés au SIREN/SIRET de l'entreprise.
- FR-009: Le système DOIT créer automatiquement une fiche dirigeant pour chaque dirigeant retourné par l'API tierce dont le nom n'existe pas déjà pour cette entreprise (dédoublonnage par nom exact au sein de la même entreprise).
- FR-010: Le système DOIT réessayer automatiquement l'appel à l'API tierce d'enrichissement des dirigeants en cas d'échec (timeout, erreur serveur) avant d'afficher un message d'erreur explicite à l'utilisateur si l'échec persiste après les tentatives.
- FR-011: Le système DOIT laisser la fiche entreprise inchangée si l'appel à l'API tierce échoue définitivement ou ne retourne aucun dirigeant, et afficher un message explicite à l'utilisateur.
- FR-048: Le système DOIT, lorsqu'un dirigeant retourné par l'API tierce est une personne morale (société dirigeante), tenter de récupérer les dirigeants personne physique de cette société — à l'exception des commissaires aux comptes, qui n'ont aucun lien de propriété réel avec l'entreprise. Si cette recherche ne renvoie que des personnes morales ou aucun résultat, la branche est abandonnée sans erreur. Cette récursion s'applique à chaque personne morale dirigeante rencontrée (un seul niveau de profondeur).
- FR-049: Le système DOIT marquer d'un "*" en suffixe du nom chaque dirigeant ajouté indirectement via une personne morale (FR-048), pour signaler qu'il dirige une société qui en détient une autre.

### Récupération d'informations via extension Chrome (API uniquement)
- FR-012: *(Remplacé par FR-050 à FR-055, voir plus bas — l'identification de la cible passe désormais par un JWT de contexte signé, pas par un état enregistré côté serveur par session.)* Le système DOIT exposer un endpoint permettant d'enregistrer, pour la session active de l'utilisateur connecté, l'identifiant de la dernière fiche (entreprise ou dirigeant) sur laquelle il a déclenché l'action de récupération d'informations supplémentaires.
- FR-013: *(Remplacé par FR-054.)* Le système DOIT exposer un endpoint permettant de recevoir un contenu texte envoyé par un appelant externe (l'extension Chrome), authentifié par le token de session JWT de l'utilisateur connecté.
- FR-014: *(Remplacé par FR-054.)* Le système DOIT associer le contenu reçu à la dernière fiche enregistrée (FR-012) pour la session de l'utilisateur ayant effectué l'appel.
- FR-015: *(Remplacé par FR-055.)* Le système DOIT rejeter avec une erreur HTTP 401 tout appel de réception de contenu si le token de session est invalide/expiré ou si aucune fiche active n'est enregistrée pour cette session, sans enregistrer aucune donnée.
- FR-016: *(Remplacé par FR-054.)* Le système DOIT enregistrer le contenu reçu comme une nouvelle note horodatée sur la fiche cible (entreprise ou dirigeant), sans écraser les champs existants de la fiche.
- FR-050: Le système DOIT proposer sur la fiche Entreprise un bouton "Récupérer des informations supplémentaires" qui génère un JWT de contexte.
- FR-051: Le système DOIT proposer le même bouton sur la fiche Dirigeant.
- FR-052: Le JWT de contexte DOIT être signé côté serveur et contenir : type de cible (entreprise|dirigeant), id de la fiche, nom de l'entreprise ou du dirigeant, identifiant de l'utilisateur émetteur, expiration (défaut 8h, configurable par variable d'environnement).
- FR-053: Le système DOIT mettre le JWT à disposition de l'extension par message de la page CRM vers l'extension (identifiant d'extension configurable par variable d'environnement), sans copier-coller manuel.
- FR-054: Le système DOIT exposer un endpoint d'enrichissement qui reçoit contenu texte + URL source + JWT de contexte, vérifie signature et expiration, et enregistre le contenu comme note horodatée d'origine "extension" sur la fiche désignée par le token — authentification par ce seul JWT (privilège minimal, pas besoin du token de session utilisateur).
- FR-055: L'endpoint d'enrichissement DOIT rejeter avec une erreur explicite (sans rien créer) tout appel avec JWT de contexte invalide, expiré, ou désignant une fiche supprimée depuis sa génération.

### Tâches et objectifs
- FR-017: Le système DOIT permettre de créer une tâche avec un statut (À faire/En cours/Terminé/Annulé) et une priorité (Basse/Moyenne/Haute).
- FR-018: Le système DOIT permettre de rattacher une tâche à au plus une entreprise (rattachement optionnel).
- FR-019: Le système DOIT permettre de rattacher une tâche à au plus un objectif (rattachement optionnel).
- FR-020: Le système DOIT permettre de créer un objectif avec un statut (À faire/En cours/Terminé/Annulé) et une priorité (Basse/Moyenne/Haute), appartenant à l'utilisateur propriétaire, sans rattachement à une entreprise.
- FR-021: Le système DOIT permettre de rattacher plusieurs tâches à un même objectif.

### Tableaux de bord
- FR-022: Le système DOIT afficher un tableau de bord présentant le nombre de tâches de l'utilisateur regroupées par statut.
- FR-023: Le système DOIT afficher un tableau de bord présentant le nombre de tâches de l'utilisateur regroupées par priorité.
- FR-024: Le système DOIT afficher un tableau de bord présentant le nombre d'objectifs de l'utilisateur regroupés par statut.
- FR-025: Le système DOIT afficher un tableau de bord présentant le nombre d'objectifs de l'utilisateur regroupés par priorité.
- FR-026: Le système DOIT, pour un Admin, permettre d'afficher ces tableaux de bord agrégés sur l'ensemble des utilisateurs.
- FR-038: Le système DOIT afficher un tableau de bord présentant le nombre d'entreprises de l'utilisateur (ou de toutes les entreprises pour un Admin, sans bascule "tous les utilisateurs" — comportement identique à FR-004) regroupées par tranche d'effectif, puis par activité au sein de chaque tranche ; les entreprises sans tranche d'effectif ou sans activité renseignée forment un groupe "Non renseigné" à chaque niveau plutôt que d'être exclues.
- FR-039: Le système DOIT permettre, depuis ce tableau de bord, d'afficher la liste des entreprises correspondant à une tranche d'effectif et/ou une activité en cliquant sur le nombre affiché à chaque niveau, y compris pour les groupes "Non renseigné".
- FR-040: Le système DOIT trier les groupes d'activité de chaque tranche d'effectif par nombre décroissant d'entreprises.
- FR-041: Le système DOIT permettre de replier/déplier chaque groupe de tranche d'effectif dans le tableau de bord entreprises ; chaque groupe est replié par défaut.

### Import en masse des entreprises
- FR-027: Le système DOIT permettre à tout utilisateur authentifié (Utilisateur ou Admin) d'importer des entreprises depuis un fichier texte délimité (CSV, délimiteur configurable).
- FR-028: Le système DOIT proposer, si des modèles d'import existent, une liste de modèles de mapping de colonnes préenregistrés parmi lesquels choisir.
- FR-029: Le système DOIT proposer, si aucun modèle ne correspond ou n'existe, un écran de mapping manuel des colonnes du fichier vers les champs de la fiche entreprise.
- FR-030: Le système DOIT permettre d'enregistrer un mapping de colonnes saisi manuellement comme nouveau modèle réutilisable, visible par tous les utilisateurs.
- FR-031: Le système DOIT rejeter toute ligne d'import dont le SIREN/SIRET correspond à une entreprise déjà existante, sans modifier la fiche existante.
- FR-032: Le système DOIT produire un rapport d'import indiquant le nombre de lignes importées avec succès et le détail (ligne, raison) de chaque ligne rejetée.
- FR-033: Le système DOIT attribuer la propriété de chaque entreprise importée avec succès à l'utilisateur ayant lancé l'import.

### Recherche
- FR-034: Le système DOIT permettre de filtrer la liste des entreprises par correspondance partielle (insensible à la casse) sur le nom, via un paramètre de recherche textuel.
- FR-037: Le système DOIT permettre de filtrer la liste des entreprises par colonne (SIREN/SIRET, ville, tranche d'effectif, activité, code NAF, date de création), en complément de la recherche par nom (FR-034) ; la correspondance est partielle et insensible à la casse pour les colonnes texte, exacte pour la tranche d'effectif (liste fermée).

### Export
- FR-042: Le système DOIT permettre d'exporter en CSV (délimiteur point-virgule) la liste des entreprises correspondant aux filtres actifs (recherche FR-034 et filtres par colonne FR-037), portant sur l'intégralité des résultats correspondants et non la seule page affichée.
- FR-043: Le système DOIT inclure dans l'export CSV, pour chaque entreprise, ses dirigeants regroupés dans une seule colonne au format "Nom (Fonction)" séparés par une virgule.
- FR-047: Le système DOIT permettre d'exporter en CSV (délimiteur point-virgule) les dirigeants des entreprises correspondant aux filtres actifs de la liste des entreprises (même périmètre que FR-042 : intégralité des résultats, pas seulement la page affichée), en 2 formats au choix : (a) l'ensemble des informations du dirigeant (nom, fonction, téléphone, email) accompagné du nom de l'entreprise, ou (b) uniquement le nom du dirigeant et le nom de l'entreprise.

### Enrichissement en masse des dirigeants
- FR-044: Le système DOIT permettre de déclencher un enrichissement en masse des dirigeants pour toutes les entreprises de l'utilisateur (ou de toutes les entreprises pour un Admin, FR-004) qui n'ont encore aucun dirigeant enregistré, en réutilisant l'API tierce d'enrichissement entreprise par entreprise (FR-008 à FR-011). Les entreprises ayant déjà au moins un dirigeant sont ignorées, sans aucune vérification de changement.
- FR-045: Le système DOIT produire un rapport d'enrichissement en masse indiquant le nombre d'entreprises enrichies avec succès et le détail (entreprise, raison) de chaque échec, sans qu'un échec n'interrompe le traitement des entreprises suivantes.
- FR-046: Le système DOIT traiter l'enrichissement en masse de façon synchrone si le nombre d'entreprises concernées est faible, et en tâche de fond au-delà d'un seuil configurable, avec suivi de statut (comme l'import CSV entreprises, FR-027).

### Notes manuelles
- FR-056: Le système DOIT permettre de créer une note manuelle sur une fiche entreprise ou dirigeant, en plus des notes créées par l'extension Chrome (FR-054).
- FR-057: Le système DOIT permettre au créateur d'une note (created_by_id) de modifier son contenu, quelle que soit son origine (manuel ou extension), à condition qu'il ait toujours accès à la fiche cible (FR-003) ; un Admin peut également modifier toute note (FR-004).
- FR-058: Le système DOIT permettre au créateur d'une note de la supprimer dans les mêmes conditions (accès toujours valide à la fiche cible) ; un Admin peut également supprimer toute note (FR-004).

### Vue dirigeants
- FR-059: Le système DOIT afficher une vue liste regroupant les dirigeants de toutes les entreprises de l'utilisateur (ou de toutes les entreprises pour un Admin, FR-004), avec le nom de l'entreprise associée à chaque dirigeant.
- FR-060: Le système DOIT permettre de trier la vue liste des dirigeants par n'importe quelle colonne affichée (nom, fonction, entreprise, téléphone, email), en ordre croissant ou décroissant, et de la filtrer par colonne (FR-036, FR-037).
- FR-061: Le système DOIT donner accès à la vue liste des dirigeants depuis le menu de navigation latéral.

### Coordonnées entreprise additionnelles
- FR-062: Le système DOIT permettre de renseigner un numéro de téléphone sur la fiche entreprise (champ optionnel).
- FR-063: Le système DOIT permettre de renseigner un site web sur la fiche entreprise (champ optionnel).
- FR-064: Le système DOIT inclure le téléphone et le site web de l'entreprise dans l'export CSV entreprises (FR-042) et les proposer comme champs disponibles au mapping d'import CSV (FR-029).

### Pagination et tri
- FR-035: Le système DOIT paginer les listes d'entreprises, de tâches et d'objectifs avec une taille de page de 20 éléments par défaut, et fournir le nombre total de pages.
- FR-036: Le système DOIT permettre de trier chaque liste par n'importe quelle colonne affichée, en ordre croissant ou décroissant, via les en-têtes de colonnes cliquables.
- FR-075: Le système DOIT afficher chaque liste triable (entreprises, dirigeants, tâches, objectifs, listes), à l'ouverture de l'écran et avant toute action de tri explicite de l'utilisateur, triée par ordre alphabétique croissant sur sa colonne de nom/titre (nom pour entreprises/dirigeants/listes, titre pour tâches/objectifs).

### Intégration Google Calendar
- FR-076: Le système DOIT proposer, sur la fiche entreprise et sur la fiche dirigeant, un bouton "Créer un rendez-vous" qui ouvre Google Calendar dans un nouvel onglet avec un événement pré-rempli : objet ("Rdv Entreprise {nom de l'entreprise}" ou "Rdv avec {nom du dirigeant}"), lieu (adresse, code postal et ville de l'entreprise — celle du dirigeant pour la fiche dirigeant), et une date/heure de départ égale à l'instant du clic (durée par défaut 1h) ; la date/heure reste entièrement modifiable par l'utilisateur sur l'interface Google avant enregistrement.
- FR-077: Le système DOIT proposer, dans le menu de navigation latéral, un lien "Calendrier" ouvrant Google Calendar (calendar.google.com) dans un nouvel onglet.

### Listes d'entreprises et de dirigeants
- FR-065: Le système DOIT permettre de créer une liste nommée pouvant contenir des entreprises et/ou des dirigeants.
- FR-066: Le système DOIT permettre de rattacher une liste à au plus un objectif (rattachement optionnel).
- FR-067: Le système DOIT permettre d'ajouter une entreprise à une liste depuis sa fiche entreprise, et un dirigeant à une liste depuis sa fiche dirigeant.
- FR-068: Le système DOIT, lors de l'ajout d'un élément à une liste, proposer un écran de sélection de la liste cible parmi les listes existantes, avec la possibilité d'en créer une nouvelle directement depuis cet écran.
- FR-069: Le système DOIT rejeter l'ajout d'un élément (entreprise ou dirigeant) déjà présent dans la liste ciblée, avec un message explicite, sans créer de doublon.
- FR-070: Le système DOIT permettre de dupliquer une liste existante : la copie contient les mêmes éléments, un nom dérivé automatiquement (ex. "Copie de <nom>"), et est rattachée à l'objectif choisi par l'utilisateur au moment de la duplication (éventuellement différent de l'original) ; la liste d'origine reste inchangée.
- FR-071: Le système DOIT permettre de retirer un élément d'une liste, ainsi que de renommer ou supprimer une liste.
- FR-072: Le système DOIT restreindre l'accès en lecture/écriture à une liste au seul utilisateur propriétaire, sauf pour un Admin (FR-003, FR-004) ; l'ajout d'un élément à une liste requiert également que l'utilisateur ait accès à la fiche entreprise/dirigeant ajoutée.
- FR-073: Le système DOIT afficher une vue liste des listes (paginée, triable, filtrable par nom et par objectif rattaché) accessible depuis le menu de navigation latéral, ainsi que la liste des listes rattachées sur la fiche objectif correspondante (FR-035, FR-036).
- FR-074: Le système DOIT afficher, pour chaque élément d'une liste, l'activité de l'entreprise correspondante : l'activité de l'entreprise elle-même si l'élément est une entreprise, ou l'activité de son unique entreprise si l'élément est un dirigeant (colonne dérivée à l'affichage, non stockée sur ListeItem).

## Exigences non-fonctionnelles
- NFR-001: Charge — FAIBLE (< 100 utilisateurs simultanés, usage interne d'équipe). Pas de cache ni de file d'attente requis.
- NFR-002: Sécurité — Authentification par mot de passe hashé (bcrypt) et session JWT ; RBAC à deux rôles (Utilisateur, Admin) avec vérification de propriété sur chaque fiche.
- NFR-003: Sécurité — L'URL et la clé d'API du service tiers d'enrichissement de dirigeants sont fournies via variables d'environnement, jamais codées en dur.
- NFR-004: Conformité — Conformité standard de sécurisation des données personnelles (chiffrement en transit HTTPS, accès contrôlé par RBAC) ; aucune fonctionnalité RGPD avancée (effacement, export, rétention) n'est requise dans ce périmètre.
- NFR-005: Disponibilité — Aucun SLA formel exigé ; hébergement laissé au choix de l'équipe technique.
- NFR-006: Sécurité — Le JWT de contexte de l'extension Chrome est signé côté serveur, expire (8h par défaut, configurable), et ne donne accès qu'à une seule action (attacher du contenu à la fiche qu'il désigne) — privilège minimal, indépendant du JWT de session utilisateur.
- NFR-007: Fiabilité — Toute opération pouvant échouer (I/O, appel réseau, service tiers, traitement de fond) DOIT être interceptée et son échec rendu visible à l'utilisateur concerné, jamais seulement loggé ou stocké de façon passive/consultable sur demande. Synchrone : erreur explicite dans la réponse (code HTTP + message). Asynchrone/arrière-plan : signal actif obligatoire (notification, badge non-neutre) — un statut neutre ne doit jamais masquer un échec total ou partiel.

## Utilisateurs et rôles
- Utilisateur : gère ses propres fiches entreprises/dirigeants/tâches/objectifs, déclenche la récupération de dirigeants et d'informations supplémentaires, importe des entreprises en masse, consulte ses propres tableaux de bord.
- Admin : tout ce que fait Utilisateur, plus la création de comptes, la consultation/modification de toutes les fiches, le transfert de propriété d'entités entre utilisateurs, et la consultation des tableaux de bord agrégés.

## Scénarios d'acceptation
- AC-001: Given un Admin connecté, When il crée un compte avec un email, un mot de passe et un rôle, Then le compte est créé et l'utilisateur peut s'authentifier avec ces identifiants.
- AC-002: Given un Utilisateur connecté propriétaire d'une fiche entreprise, When un autre Utilisateur tente d'accéder à cette fiche, Then l'accès est refusé.
- AC-003: Given un Admin connecté, When il transfère les entités d'un Utilisateur A vers un Utilisateur B, Then les entités sélectionnées appartiennent désormais à l'Utilisateur B.
- AC-004: Given une fiche entreprise avec un SIREN valide, When l'utilisateur déclenche la récupération des dirigeants et que l'API tierce répond avec succès, Then une fiche dirigeant est créée pour chaque dirigeant retourné non déjà présent.
- AC-005: Given une fiche entreprise avec un SIREN valide, When l'API tierce échoue après les tentatives de réessai, Then un message d'erreur est affiché et aucune fiche dirigeant n'est créée.
- AC-006: *(Remplacé par AC-018/AC-019.)* Given un utilisateur ayant déclenché la récupération d'informations sur une fiche entreprise, When l'extension Chrome envoie du contenu authentifié par le token de session valide, Then une nouvelle note horodatée est ajoutée à cette fiche.
- AC-007: *(Remplacé par AC-020.)* Given un appel de réception de contenu sans session active enregistrée, When l'appel est reçu, Then le système retourne une erreur 401 et n'enregistre aucune donnée.
- AC-008: Given une tâche rattachée à un objectif, When l'utilisateur consulte le tableau de bord des tâches, Then la tâche est comptée dans le groupe correspondant à son statut et à sa priorité.
- AC-009: Given un fichier d'import contenant une ligne avec un SIREN déjà existant, When l'import est lancé, Then cette ligne est rejetée et listée dans le rapport d'erreurs, et la fiche existante n'est pas modifiée.
- AC-010: Given un modèle d'import existant, When un utilisateur lance un nouvel import, Then il peut sélectionner ce modèle dans une liste sans ressaisir le mapping.
- AC-011: Given une liste d'entreprises contenant "Acme" et "Globex", When l'utilisateur saisit "acme" dans la barre de recherche, Then seule "Acme" apparaît dans les résultats.
- AC-012: Given une entreprise sans tranche d'effectif ni activité renseignée, When l'utilisateur consulte le tableau de bord entreprises, Then elle est comptée dans le groupe "Non renseigné" à chaque niveau, et un clic sur son nombre affiche la liste des entreprises correspondantes.
- AC-013: Given une tranche d'effectif comptant plusieurs activités avec des nombres d'entreprises différents, When l'utilisateur consulte le tableau de bord entreprises, Then les activités apparaissent triées du plus grand au plus petit nombre, et le groupe de tranche est replié jusqu'à ce que l'utilisateur clique dessus pour le déplier.
- AC-014: Given une liste d'entreprises filtrée par un critère de recherche ou de colonne, When l'utilisateur lance l'export CSV, Then le fichier généré ne contient que les entreprises correspondant au filtre actif, quelle que soit la page affichée à l'écran.
- AC-015: Given une base contenant des entreprises avec et sans dirigeant, When un utilisateur déclenche l'enrichissement en masse, Then seules les entreprises sans aucun dirigeant sont interrogées auprès de l'API tierce, et le rapport final indique le nombre de succès et d'échecs.
- AC-016: Given une liste d'entreprises filtrée, When l'utilisateur lance l'export CSV des dirigeants au format complet, Then le fichier contient une ligne par dirigeant des entreprises filtrées, avec toutes ses informations et le nom de son entreprise.
- AC-017: Given une entreprise dont un dirigeant retourné par l'API est une personne morale de contrôle (hors commissaire aux comptes), When l'enrichissement est déclenché, Then les dirigeants personne physique de cette personne morale sont ajoutés avec un "*" à la fin de leur nom.
- AC-018: Given une fiche Entreprise (ou Dirigeant), When l'utilisateur clique sur "Récupérer des informations supplémentaires", Then un JWT de contexte contenant le nom de la fiche et expirant dans 8h (configurable) est généré et transmis à l'extension.
- AC-019: Given un JWT de contexte valide désignant l'entreprise X, When l'endpoint d'enrichissement reçoit contenu + URL source + ce JWT, Then une note horodatée d'origine "extension" avec l'URL source apparaît sur la fiche X.
- AC-020: Given un JWT de contexte expiré, invalide, ou désignant une fiche supprimée, When l'endpoint d'enrichissement le reçoit, Then l'appel est rejeté avec une erreur explicite et rien n'est créé.
- AC-021: Given une note créée manuellement par un Utilisateur, When ce même utilisateur modifie ou supprime la note (y compris une note d'origine extension), Then la note est mise à jour ou supprimée avec succès.
- AC-022: Given une note créée par un autre utilisateur (non Admin), When un utilisateur tente de la modifier ou de la supprimer, Then l'accès est refusé (403).
- AC-023: Given des dirigeants répartis sur plusieurs entreprises de l'utilisateur, When l'utilisateur consulte la vue liste des dirigeants et trie ou filtre par une colonne (ex. nom de l'entreprise), Then la liste affichée reflète le tri/filtre appliqué, restreinte à ses propres entreprises.
- AC-024: Given une fiche Entreprise, When l'utilisateur clique sur "Ajouter à une liste" et choisit une liste existante dans l'écran de sélection, Then l'entreprise apparaît dans le contenu de cette liste.
- AC-025: Given une fiche Dirigeant, When l'utilisateur clique sur "Ajouter à une liste" et crée une nouvelle liste directement depuis l'écran de sélection, Then une liste est créée et le dirigeant y est ajouté.
- AC-026: Given une liste rattachée à un objectif A et contenant des éléments, When l'utilisateur la duplique vers un objectif B, Then une nouvelle liste contenant les mêmes éléments est créée et rattachée à l'objectif B, sans modifier la liste originale.
- AC-027: Given une liste contenant déjà une entreprise, When l'utilisateur tente de l'ajouter une seconde fois à la même liste, Then l'ajout est refusé avec un message explicite et aucun doublon n'est créé.
- AC-028: Given un écran de liste triable (entreprises, dirigeants, tâches, objectifs, listes), When l'utilisateur ouvre l'écran sans avoir cliqué sur un en-tête de colonne, Then les éléments apparaissent triés par ordre alphabétique croissant sur le nom/titre.
- AC-029: Given une fiche entreprise avec une adresse renseignée, When l'utilisateur clique sur "Créer un rendez-vous", Then un nouvel onglet Google Calendar s'ouvre avec l'objet "Rdv Entreprise {nom}" et le lieu pré-rempli avec l'adresse de l'entreprise.
- AC-030: Given une fiche dirigeant, When l'utilisateur clique sur "Créer un rendez-vous", Then un nouvel onglet Google Calendar s'ouvre avec l'objet "Rdv avec {nom du dirigeant}" et le lieu pré-rempli avec l'adresse de l'entreprise à laquelle le dirigeant est rattaché.

## Edge cases
- EC-001: Que se passe-t-il si le SIREN/SIRET saisi sur une fiche entreprise n'est pas valide (format incorrect) ? → Le système DOIT rejeter la saisie avec un message de validation avant enregistrement.
- EC-002: Que se passe-t-il si l'API tierce d'enrichissement retourne un dirigeant déjà présent pour l'entreprise ? → Aucune fiche dupliquée n'est créée (FR-009).
- EC-003: Que se passe-t-il si un Utilisateur standard tente de créer un compte ou de transférer des entités ? → Le système DOIT refuser l'action (réservée à l'Admin).
- EC-004: Que se passe-t-il si le fichier d'import contient une colonne SIREN/SIRET manquante ou vide sur une ligne ? → La ligne est rejetée et listée dans le rapport d'erreurs (FR-032).
- EC-005: *(Obsolète depuis le remplacement de FR-012 à FR-016 par FR-050 à FR-055 : chaque JWT de contexte est propre à un clic, il n'y a plus d'état "session" partagé entre onglets à écraser.)* Que se passe-t-il si l'extension Chrome envoie du contenu après que l'utilisateur a déclenché une nouvelle récupération sur une autre fiche dans le même onglet ? → Le contenu est associé à la fiche la plus récemment enregistrée pour cette session (FR-014).
- EC-006: Que se passe-t-il si un Admin transfère une partie seulement des entités d'un utilisateur ? → Seules les entités explicitement sélectionnées changent de propriétaire ; les autres restent inchangées.
- EC-007: Que se passe-t-il si aucune entreprise n'a de tranche d'effectif ou d'activité renseignée ? → Un seul groupe "Non renseigné" agrège l'ensemble des entreprises concernées, sans erreur (FR-039).
- EC-008: Que se passe-t-il si plusieurs activités d'une même tranche ont le même nombre d'entreprises ? → Elles sont ordonnées alphabétiquement entre elles, le groupe "Non renseigné" étant placé en dernier en cas d'égalité (FR-040).
- EC-009: Que se passe-t-il si une entreprise exportée a plusieurs dirigeants ? → Ils apparaissent dans une seule cellule CSV, séparés par une virgule, au format "Nom (Fonction)" (FR-043).
- EC-010: Que se passe-t-il si aucune entreprise de l'utilisateur n'est éligible à l'enrichissement en masse (toutes ont déjà un dirigeant) ? → Le job se termine immédiatement avec 0 entreprise traitée, sans appel à l'API tierce ni erreur.
- EC-011: Que se passe-t-il si une entreprise de la liste filtrée n'a aucun dirigeant lors de l'export dirigeants ? → Elle n'apparaît simplement pas dans le fichier CSV (aucune ligne), sans erreur (FR-047).
- EC-012: Que se passe-t-il si la personne morale dirigeante n'a elle-même que des dirigeants personne morale (ou aucun dirigeant) ? → Aucun dirigeant n'est créé pour cette branche, sans erreur, et le reste de l'enrichissement se poursuit normalement (FR-048).
- EC-013: Que se passe-t-il si la fiche désignée par un JWT de contexte a été supprimée entre sa génération et l'envoi du contenu par l'extension ? → L'appel est rejeté explicitement (404), sans rien créer (FR-055).
- EC-014: Que se passe-t-il si un utilisateur non créateur (et non Admin) tente de modifier ou supprimer une note ? → Le système DOIT refuser l'action avec une erreur 403, sans modifier ni supprimer la note (FR-057, FR-058).
- EC-015: Que se passe-t-il si le créateur d'une note n'a plus accès à la fiche cible (transfert de propriété, FR-005) ? → Le système DOIT refuser la modification/suppression (403) ; seuls le nouveau propriétaire (pour les notes qu'il crée lui-même) ou un Admin peuvent désormais agir sur les notes de cette fiche.
- EC-016: Que se passe-t-il si `url_source` (contenu envoyé par l'extension) n'est pas une URL http(s) (ex. "javascript:...") ? → Le système DOIT rejeter la requête (422) sans créer de note (protection contre l'injection de script via le lien affiché sur la fiche).
- EC-017: Que se passe-t-il si l'utilisateur tente d'ajouter à une liste une entreprise ou un dirigeant auquel il n'a pas accès ? → Le système DOIT refuser l'action (403), cohérent avec FR-003 (FR-072).
- EC-018: Que se passe-t-il si l'objectif rattaché à une liste est supprimé ? → La liste n'est pas supprimée ; son rattachement est simplement retiré (objectif_id à vide), comme pour les tâches (FR-021, FR-071).
- EC-019: Que se passe-t-il si l'entreprise n'a ni adresse, ni code postal, ni ville renseignés lors de la création d'un rendez-vous ? → Le paramètre lieu de l'URL Google Calendar est omis (champ laissé vide, modifiable directement sur l'interface Google), sans erreur (FR-076).

## Critères de succès
- Un Admin peut créer un compte et transférer la propriété d'entités entre utilisateurs sans intervention technique.
- Un utilisateur obtient les dirigeants d'une entreprise enrichie en un seul clic, avec un message clair en cas d'échec.
- Une note issue de la navigation web externe apparaît sur la bonne fiche dans la minute suivant son envoi par l'extension.
- Un import de plusieurs centaines d'entreprises se termine avec un rapport indiquant précisément les lignes en erreur.
- Les tableaux de bord reflètent en temps réel le nombre de tâches/objectifs par statut et priorité.

## Entités métier
- **Utilisateur** : id, nom, email (unique), mot_de_passe_hash, rôle (Utilisateur/Admin).
- **Entreprise** : id, nom, siren_siret (unique, obligatoire), adresse (optionnel), telephone (optionnel), site_web (optionnel), owner_id (FK Utilisateur).
- **Dirigeant** : id, nom, fonction (optionnel), entreprise_id (FK Entreprise).
- **Note** : id, contenu (texte), cible_type (entreprise/dirigeant), cible_id, origine (manuel/extension), url_source (optionnel, si origine=extension), créée_par (FK Utilisateur), date_création. Modifiable et supprimable par son créateur ou par un Admin, quelle que soit l'origine (FR-057, FR-058).
- **Tâche** : id, titre, description (optionnel), statut, priorité, date_échéance (optionnel), entreprise_id (FK optionnel), objectif_id (FK optionnel), owner_id (FK Utilisateur).
- **Objectif** : id, titre, description (optionnel), statut, priorité, date_cible (optionnel), owner_id (FK Utilisateur).
- **ModèleImport** : id, nom, mapping_colonnes (JSON), délimiteur, créé_par (FK Utilisateur).
- **Liste** : id, nom, objectif_id (FK optionnel), owner_id (FK Utilisateur). Contient des éléments polymorphes (entreprise ou dirigeant, cible_type/cible_id comme pour Note) ; un même élément ne peut apparaître deux fois dans la même liste (FR-069). L'activité affichée pour chaque élément (FR-074) est dérivée de l'entreprise au moment de l'affichage, jamais stockée sur l'élément — un dirigeant n'ayant qu'une seule entreprise (FK obligatoire sur Dirigeant), cette valeur est toujours unique par élément.

## Intégrations externes
- **API tierce d'enrichissement de dirigeants** : service externe consommé, identifié via SIREN/SIRET, URL et clé API en variables d'environnement (fournisseur non figé, choisi par l'équipe technique). Échec → réessai automatique puis message d'erreur, fiche inchangée.
- **Extension Chrome** : client externe consommant l'API du CRM, hors périmètre de développement. Contrat (FR-050 à FR-055) : la fiche CRM génère, par clic, un JWT de contexte signé (type de cible, id, nom, utilisateur émetteur, expiration 8h configurable) transmis à l'extension par message page→extension ; l'extension authentifie sa requête d'enrichissement avec ce seul JWT (pas de partage du token de session) ; échec (JWT invalide/expiré/fiche supprimée) → rejet explicite, aucune donnée enregistrée. Contrat détaillé documenté dans `EXTENSION_API.md`.

## Hors périmètre
- Le développement de l'extension Chrome elle-même (manifest, scripts, UI de confirmation côté extension) — seule l'API CRM qu'elle appelle est livrée.
- Conformité RGPD avancée (droit à l'effacement, export, politique de rétention).
- SSO entreprise et authentification multi-facteurs.
- Gestion multi-tenant (organisations distinctes) — un seul espace partagé Utilisateur/Admin.

## Hypothèses
- Le dédoublonnage des dirigeants retournés par l'API tierce se fait par nom exact au sein de la même entreprise (non confirmé explicitement, impact limité).
- Le rapport d'import (FR-032) est affiché à l'écran avec le détail des lignes rejetées ; le format exact (export téléchargeable) est laissé à l'implémentation.
- Le nombre de tentatives de réessai pour l'API tierce d'enrichissement est fixé à 3 avec backoff exponentiel, configurable via variable d'environnement.
- Les champs optionnels des entités (adresse, description, dates) suivent les conventions standard du blueprint CRM sans validation métier spécifique au-delà des types.
- L'intégration Google Calendar (FR-076, FR-077) repose sur le paramètre `action=TEMPLATE` de l'URL `calendar.google.com/calendar/render`, un mécanisme non documenté officiellement par Google mais stable et largement utilisé pour pré-remplir un événement ; aucune authentification applicative (OAuth) n'est requise, l'utilisateur doit simplement être déjà connecté à son compte Google dans le navigateur.

## Configuration environnement
- Venv Python : `.venv` (à créer)
- Base de données :
  - **Dev** : instance PostgreSQL **déjà existante**, non provisionnée par ce dépôt — host `localhost`, port `5434`, base `reach_my_goals`, utilisateur `postgres`, mot de passe `postgres`.
  - **Prod** : **nouvelle** instance PostgreSQL à provisionner, port standard `5432` (host, base et identifiants définis par l'équipe technique selon l'environnement de déploiement).
  - Dans les deux cas, la connexion est fournie via `DATABASE_URL` en variable d'environnement, jamais en dur dans le code.

## Checklist qualité
- [x] Chaque rôle utilisateur est explicitement identifié et confirmé (jamais déduit) — Utilisateur et Admin confirmés en Question 1.
- [x] Chaque acteur externe (consommateur ou producteur d'API) précise comment il identifie sa cible et le comportement en cas d'échec — Extension Chrome et API tierce d'enrichissement, voir section Intégrations externes.
- [x] Aucun détail d'implémentation dans les Critères de succès.
- [x] Chaque exigence fonctionnelle (FR-xxx) est testable et non ambiguë, et ne couvre qu'une seule cible (atomicité respectée).
- [x] Chaque exigence non-fonctionnelle (NFR-xxx) est mesurable, y compris la NFR-Charge.
- [x] Les scénarios d'acceptation couvrent les flux principaux.
- [x] Les edge cases couvrent les cas d'erreur et les accès non autorisés.
- [x] Le périmètre est clairement borné (Hors périmètre rempli).
- [x] Chaque hypothèse non confirmée par l'utilisateur est documentée.

## Couverture par catégorie
| Catégorie | Statut |
|---|---|
| Périmètre fonctionnel | Résolu |
| Modèle de données | Résolu |
| Flux UX et interaction | Résolu |
| Exigences non-fonctionnelles | Résolu |
| Intégrations externes | Résolu |
| Edge cases et erreurs | Résolu |
| Terminologie | Clair |
| Signaux de complétion | Résolu |
| Configuration d'exécution | Résolu |
