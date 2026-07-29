# Écrans — Reach My Goals (CRM)

## Layout général
- Présence : sur tous les écrans authentifiés, sauf Connexion (`/login`).
- Header : bandeau horizontal en haut, pleine largeur. Logo/nom de l'application à gauche ; à droite, nom de l'utilisateur connecté + son rôle, et bouton "Déconnexion".
- Barre de navigation : sidebar verticale fixe à gauche, sous le header. Liens : Tableau de bord, Entreprises, Dirigeants, Tâches, Objectifs, Listes — visibles pour Utilisateur et Admin. Lien "Calendrier" (FR-077) ouvrant Google Calendar dans un nouvel onglet — pas un écran interne de l'application. Lien supplémentaire "Utilisateurs" visible uniquement pour Admin, menant à `/admin/utilisateurs`.
- Zone de contenu : à droite de la sidebar, sous le header — affiche l'écran actif.
- Comportement : le lien de la sidebar correspondant à l'écran actif est mis en surbrillance.

## Connexion
- Route : `/login`
- Rôle(s) : Tous (non authentifié)
- FR-xxx couvertes : FR-002
- Objectif : Authentifier l'utilisateur et démarrer une session.
- Éléments clés : formulaire email/mot de passe, bouton "Se connecter".
- Navigation : point d'entrée unique de l'application → redirige vers Tableau de bord après connexion réussie.
- États particuliers : message d'erreur inline si identifiants invalides.

## Tableau de bord
- Route : `/`
- Rôle(s) : Utilisateur, Admin
- FR-xxx couvertes : FR-022, FR-023, FR-024, FR-025, FR-026, FR-038, FR-039, FR-040, FR-041
- Objectif : Donner une vue synthétique des tâches et objectifs par statut et priorité, et des entreprises par tranche d'effectif et activité.
- Éléments clés : 4 widgets (Tâches par statut, Tâches par priorité, Objectifs par statut, Objectifs par priorité) ; pour Admin, sélecteur "Mes éléments / Tous les utilisateurs" sur ces 4 widgets. Un 5e widget "Entreprises par tranche d'effectif et activité" : arbre à deux niveaux, chaque groupe de tranche d'effectif repliable (replié par défaut, pour éviter une liste indigeste) et affichant un nombre cliquable ; une fois déplié, les activités de la tranche apparaissent triées par nombre décroissant d'entreprises ; pour Admin, toujours agrégé sur toutes les entreprises (comme la Liste des entreprises, pas de sélecteur séparé ici).
- Navigation : accessible depuis la sidebar ; clic sur un widget tâches/objectifs → Liste des tâches ou Liste des objectifs filtrée ; clic sur un nombre du widget entreprises → Liste des entreprises filtrée par tranche d'effectif et/ou activité (y compris pour les groupes "Non renseigné").
- États particuliers : widget vide si aucune tâche/objectif/entreprise dans le groupe ; les entreprises sans tranche d'effectif ou sans activité renseignée apparaissent sous "Non renseigné" (EC-007).

## Liste des entreprises
- Route : `/entreprises`
- Rôle(s) : Utilisateur (ses entreprises), Admin (toutes, avec filtre propriétaire)
- FR-xxx couvertes : FR-004, FR-034, FR-037, FR-042, FR-043, FR-044, FR-045, FR-046, FR-047, FR-064, FR-075
- Objectif : Consulter et rechercher les entreprises, accéder à une fiche, lancer la création, l'import, l'export (entreprises ou dirigeants) ou l'enrichissement en masse des dirigeants.
- Éléments clés : tableau triable/filtrable (colonnes : nom, SIREN/SIRET, ville, tranche d'effectif, activité, code NAF, date création), trié par nom croissant par défaut (FR-075) ; barre de recherche par nom ; ligne de filtres par colonne sous les en-têtes (FR-037) ; bouton "Exporter en CSV" (téléchargement du fichier, portant sur l'intégralité des résultats filtrés, incluant téléphone et site web — FR-064 — dirigeants inclus dans une colonne "Nom (Fonction)" séparés par des virgules) ; bouton "Exporter les dirigeants (complet)" et bouton "Exporter les dirigeants (nom/entreprise)" (2 formats CSV distincts, même périmètre filtré, FR-047) ; bouton "Enrichir les dirigeants manquants" (lance l'enrichissement en masse pour les entreprises sans dirigeant, affiche un panneau de suivi/rapport sous le tableau une fois terminé) ; bouton "Nouvelle entreprise" ; bouton "Importer des entreprises".
- Navigation : depuis la sidebar ; clic sur une ligne → Fiche entreprise ; bouton "Nouvelle entreprise" → Fiche entreprise vierge ; bouton "Importer" → Import des entreprises ; boutons "Exporter…" → téléchargement direct, pas de changement d'écran ; bouton "Enrichir les dirigeants manquants" → reste sur l'écran, affiche le rapport en bas de page une fois le traitement terminé.
- États particuliers : standard (liste vide → bouton de création mis en avant) ; enrichissement en masse — panneau "Traitement en cours…" pendant le job, puis compteur succès/échecs et tableau des entreprises en échec (FR-045) ; si aucune entreprise n'est éligible, rapport à 0/0 sans erreur (EC-010).

## Fiche entreprise
- Route : `/entreprises/[id]`
- Rôle(s) : Utilisateur propriétaire, Admin
- FR-xxx couvertes : FR-003, FR-006, FR-007, FR-008, FR-009, FR-010, FR-011, FR-018, FR-048, FR-049, FR-050, FR-052, FR-053, FR-056, FR-057, FR-058, FR-062, FR-063, FR-067, FR-068, FR-069, FR-076
- Objectif : Consulter/modifier une entreprise, ses dirigeants, ses notes et ses tâches liées.
- Éléments clés : formulaire d'édition (nom, SIREN/SIRET, adresse, téléphone, site web — FR-062/FR-063) ; bouton "Créer un rendez-vous" ouvrant Google Calendar dans un nouvel onglet, objet et lieu pré-remplis avec le nom et l'adresse de l'entreprise (FR-076) ; bouton "Récupérer les dirigeants" (spinner pendant l'appel, message de succès/erreur ; inclut les dirigeants retrouvés indirectement via une société dirigeante, marqués d'un "*" en fin de nom, FR-048/FR-049) ; liste des dirigeants liés (lien vers leur fiche) avec bouton "Ajouter un dirigeant" ; bouton "Récupérer des informations supplémentaires" (génère un JWT de contexte contenant le nom de l'entreprise, le transmet à l'extension Chrome, puis ouvre un nouvel onglet de recherche — FR-050, FR-052, FR-053) ; bouton "Ajouter à une liste" ouvrant une modale de sélection de liste (recherche par nom, tri, pagination, création d'une nouvelle liste directement depuis cette modale, FR-067/FR-068) — message d'erreur explicite si l'entreprise est déjà dans la liste choisie (FR-069) ; liste horodatée des notes, créable/modifiable/supprimable par son créateur ou un Admin (FR-056 à FR-058, affiche l'URL source si la note vient de l'extension) ; liste des tâches liées à l'entreprise.
- Navigation : depuis Liste des entreprises ; vers Fiche dirigeant ; vers Liste des tâches (filtrée par entreprise).
- États particuliers : EC-001 (SIREN/SIRET invalide → message de validation avant enregistrement) ; accès refusé si l'utilisateur n'est pas propriétaire et n'est pas Admin (AC-002) ; message d'erreur si l'enrichissement échoue après réessais (AC-005).

## Fiche dirigeant
- Route : `/dirigeants/[id]`
- Rôle(s) : Utilisateur propriétaire de l'entreprise rattachée, Admin
- FR-xxx couvertes : FR-003, FR-007, FR-051, FR-052, FR-053, FR-056, FR-057, FR-058, FR-067, FR-068, FR-069, FR-076
- Objectif : Consulter/modifier un dirigeant et ses notes.
- Éléments clés : formulaire (nom, fonction) ; bouton "Créer un rendez-vous" ouvrant Google Calendar dans un nouvel onglet, objet pré-rempli avec le nom du dirigeant, lieu pré-rempli avec l'adresse de son entreprise (FR-076) ; bouton "Récupérer des informations supplémentaires" (même mécanisme de JWT de contexte que la fiche entreprise, FR-051 à FR-053) ; bouton "Ajouter à une liste" (même modale de sélection/création que sur la fiche entreprise, FR-067 à FR-069) ; liste horodatée des notes, créable/modifiable/supprimable par son créateur ou un Admin (FR-056 à FR-058, affiche l'URL source si la note vient de l'extension).
- Navigation : depuis Fiche entreprise ; retour vers Fiche entreprise.
- États particuliers : accès refusé si l'utilisateur n'est pas propriétaire de l'entreprise rattachée et n'est pas Admin.

## Liste des dirigeants
- Route : `/dirigeants`
- Rôle(s) : Utilisateur (dirigeants des entreprises dont il est propriétaire), Admin (tous, FR-004)
- FR-xxx couvertes : FR-059, FR-060, FR-061, FR-075
- Objectif : Consulter l'ensemble des dirigeants toutes entreprises confondues, avec le nom de l'entreprise associée à chacun.
- Éléments clés : tableau triable/filtrable (colonnes : nom, fonction, entreprise, téléphone, email), trié par nom croissant par défaut (FR-075) ; ligne de filtres par colonne sous les en-têtes (FR-060) ; nom d'entreprise affiché en lien vers sa fiche.
- Navigation : depuis la sidebar (FR-061) ; clic sur un dirigeant → Fiche dirigeant ; clic sur une entreprise → Fiche entreprise.
- États particuliers : standard (liste vide → message "Aucun dirigeant.").

## Liste des tâches
- Route : `/taches`
- Rôle(s) : Utilisateur (ses tâches), Admin (toutes, avec filtre propriétaire)
- FR-xxx couvertes : FR-003, FR-004, FR-017, FR-018, FR-019, FR-075
- Objectif : Consulter, créer, modifier les tâches et les rattacher à une entreprise et/ou un objectif.
- Éléments clés : tableau triable/filtrable (colonnes : titre, statut, priorité, date d'échéance, entreprise liée, objectif lié), trié par titre croissant par défaut (FR-075) ; filtres par statut/priorité ; bouton "Nouvelle tâche" ouvrant un panneau latéral (titre, description, statut, priorité, échéance, bouton "Choisir…" ouvrant une modale de sélection d'entreprise avec recherche par nom, tri et pagination — remplace l'entreprise déjà rattachée le cas échéant, bouton "Retirer" pour un rattachement optionnel vide ; sélecteur objectif optionnel) ; édition via clic sur une ligne.
- Navigation : depuis la sidebar et depuis Tableau de bord (clic sur un widget tâches) ; clic sur l'entreprise/objectif liée → fiche correspondante.
- États particuliers : standard.

## Liste des objectifs
- Route : `/objectifs`
- Rôle(s) : Utilisateur (ses objectifs), Admin (tous, avec filtre propriétaire)
- FR-xxx couvertes : FR-004, FR-020, FR-075
- Objectif : Consulter et créer des objectifs.
- Éléments clés : tableau triable/filtrable (colonnes : titre, statut, priorité, date cible), trié par titre croissant par défaut (FR-075) ; bouton "Nouvel objectif" (formulaire titre, description, statut, priorité, date cible).
- Navigation : depuis la sidebar et Tableau de bord ; clic sur une ligne → Fiche objectif.
- États particuliers : standard.

## Fiche objectif
- Route : `/objectifs/[id]`
- Rôle(s) : Utilisateur propriétaire, Admin
- FR-xxx couvertes : FR-003, FR-020, FR-021, FR-073
- Objectif : Consulter/modifier un objectif, la liste des tâches et des listes qui lui sont rattachées.
- Éléments clés : formulaire d'édition ; liste des tâches rattachées (titre, statut, priorité) ; liste des listes rattachées (nom, lien vers chaque fiche liste).
- Navigation : depuis Liste des objectifs ; vers Liste des tâches (filtrée par objectif) ; vers Liste des listes (filtrée par objectif) ; vers Fiche liste.
- États particuliers : accès refusé si non propriétaire et non Admin.

## Liste des listes
- Route : `/listes`
- Rôle(s) : Utilisateur (ses listes), Admin (toutes, avec filtre propriétaire)
- FR-xxx couvertes : FR-004, FR-065, FR-066, FR-073, FR-075
- Objectif : Consulter, rechercher et créer des listes d'entreprises et/ou de dirigeants.
- Éléments clés : tableau triable/filtrable (colonnes : nom, objectif rattaché, nombre d'éléments), trié par nom croissant par défaut (FR-075) ; barre de recherche par nom ; bouton "Nouvelle liste" (formulaire nom, objectif optionnel) ; bouton "Supprimer" par ligne.
- Navigation : depuis la sidebar et depuis Fiche objectif (lien "Voir dans Listes", filtré par objectif) ; clic sur une ligne → Fiche liste.
- États particuliers : standard (liste vide → bouton de création mis en avant).

## Fiche liste
- Route : `/listes/[id]`
- Rôle(s) : Utilisateur propriétaire, Admin
- FR-xxx couvertes : FR-003, FR-065, FR-066, FR-070, FR-071, FR-072, FR-074
- Objectif : Consulter/modifier une liste, gérer ses éléments et la dupliquer vers un autre objectif.
- Éléments clés : formulaire d'édition (nom, objectif rattaché optionnel) ; tableau des éléments (type entreprise/dirigeant, nom avec lien vers la fiche correspondante, activité de l'entreprise — la sienne si l'élément est une entreprise, celle de son unique entreprise si l'élément est un dirigeant, "—" si non renseignée — bouton "Retirer" par ligne) ; sélecteur d'objectif cible + bouton "Dupliquer" (crée une copie nommée "Copie de <nom>", rattachée à l'objectif choisi, et y navigue) ; bouton "Supprimer" la liste.
- Navigation : depuis Liste des listes ; depuis Fiche objectif ; vers Fiche entreprise/Fiche dirigeant (clic sur un élément) ; vers la nouvelle Fiche liste après duplication.
- États particuliers : accès refusé si non propriétaire et non Admin ; liste sans élément → message "Aucun élément dans cette liste.".

## Import des entreprises
- Route : `/entreprises/import`
- Rôle(s) : Utilisateur, Admin
- FR-xxx couvertes : FR-027, FR-028, FR-029, FR-030, FR-064
- Objectif : Importer un fichier d'entreprises en choisissant ou créant un modèle de mapping.
- Éléments clés : étape 1 — upload fichier + délimiteur ; étape 2 — si des modèles existent, liste déroulante de sélection, sinon écran de mapping manuel (associer chaque colonne du fichier à un champ entreprise, y compris téléphone et site web — FR-064) avec case "Enregistrer comme modèle" + champ nom du modèle ; bouton "Lancer l'import".
- Navigation : depuis Liste des entreprises (bouton "Importer") ; vers Rapport d'import après lancement.
- États particuliers : erreur si le fichier est invalide/illisible (message avant de passer à l'étape de mapping).

## Rapport d'import
- Route : affiché après soumission de l'import (résultat de `/entreprises/import`)
- Rôle(s) : Utilisateur, Admin
- FR-xxx couvertes : FR-031, FR-032, FR-033
- Objectif : Afficher le résultat d'un import (succès/rejets).
- Éléments clés : compteur "X importées / Y rejetées" ; tableau des lignes rejetées (numéro de ligne, raison) ; bouton retour vers Liste des entreprises.
- Navigation : depuis Import des entreprises (après soumission) ; vers Liste des entreprises.
- États particuliers : standard (0 rejet → tableau vide avec message "Aucune ligne rejetée").

## Gestion des utilisateurs
- Route : `/admin/utilisateurs`
- Rôle(s) : Admin uniquement
- FR-xxx couvertes : FR-001, FR-005
- Objectif : Créer des comptes utilisateurs et transférer la propriété d'entités entre utilisateurs.
- Éléments clés : tableau des utilisateurs (nom, email, rôle) ; bouton "Nouvel utilisateur" (formulaire nom, email, mot de passe, rôle) ; action "Transférer la propriété" par ligne ouvrant une modale (sélection utilisateur destinataire, sélection des entités à transférer par type — entreprises/dirigeants/tâches/objectifs — avec option "tout sélectionner").
- Navigation : depuis la sidebar (lien visible uniquement pour Admin).
- États particuliers : accès refusé si un Utilisateur standard tente d'y accéder (EC-003).

## Couverture FR-xxx
| FR-xxx | Écran(s) | Couvert |
|---|---|---|
| FR-001 | Gestion des utilisateurs | ✅ |
| FR-002 | Connexion | ✅ |
| FR-003 | Fiche entreprise, Fiche dirigeant, Liste des tâches, Fiche objectif | ✅ |
| FR-004 | Liste des entreprises, Liste des tâches, Liste des objectifs | ✅ |
| FR-005 | Gestion des utilisateurs | ✅ |
| FR-006 | Fiche entreprise | ✅ |
| FR-007 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-008 | Fiche entreprise | ✅ |
| FR-009 | Fiche entreprise | ✅ |
| FR-010 | Fiche entreprise | ✅ |
| FR-011 | Fiche entreprise | ✅ |
| FR-012 | *(Remplacé par FR-050/FR-051)* | ⤳ |
| FR-013 | *(Remplacé par FR-054)* | ⤳ |
| FR-014 | *(Remplacé par FR-054)* | ⤳ |
| FR-015 | *(Remplacé par FR-055)* | ⤳ |
| FR-016 | *(Remplacé par FR-054)* | ⤳ |
| FR-017 | Liste des tâches | ✅ |
| FR-018 | Liste des tâches, Fiche entreprise | ✅ |
| FR-019 | Liste des tâches, Fiche objectif | ✅ |
| FR-020 | Liste des objectifs, Fiche objectif | ✅ |
| FR-021 | Fiche objectif | ✅ |
| FR-022 | Tableau de bord | ✅ |
| FR-023 | Tableau de bord | ✅ |
| FR-024 | Tableau de bord | ✅ |
| FR-025 | Tableau de bord | ✅ |
| FR-026 | Tableau de bord | ✅ |
| FR-027 | Import des entreprises | ✅ |
| FR-028 | Import des entreprises | ✅ |
| FR-029 | Import des entreprises | ✅ |
| FR-030 | Import des entreprises | ✅ |
| FR-031 | Rapport d'import | ✅ |
| FR-032 | Rapport d'import | ✅ |
| FR-033 | Rapport d'import | ✅ |
| FR-034 | Liste des entreprises | ✅ |
| FR-035 | Liste des entreprises, Liste des tâches, Liste des objectifs, Gestion des utilisateurs | ✅ |
| FR-036 | Liste des entreprises, Liste des tâches, Liste des objectifs, Gestion des utilisateurs | ✅ |
| FR-037 | Liste des entreprises | ✅ |
| FR-038 | Tableau de bord | ✅ |
| FR-039 | Tableau de bord, Liste des entreprises | ✅ |
| FR-040 | Tableau de bord | ✅ |
| FR-041 | Tableau de bord | ✅ |
| FR-042 | Liste des entreprises | ✅ |
| FR-043 | Liste des entreprises | ✅ |
| FR-044 | Liste des entreprises | ✅ |
| FR-045 | Liste des entreprises | ✅ |
| FR-046 | Liste des entreprises | ✅ |
| FR-047 | Liste des entreprises | ✅ |
| FR-048 | Fiche entreprise, Liste des entreprises | ✅ |
| FR-049 | Fiche entreprise, Liste des entreprises | ✅ |
| FR-050 | Fiche entreprise | ✅ |
| FR-051 | Fiche dirigeant | ✅ |
| FR-052 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-053 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-054 | — (acteur externe : extension Chrome) | n/a |
| FR-055 | — (acteur externe : extension Chrome) | n/a |
| FR-056 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-057 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-058 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-059 | Liste des dirigeants | ✅ |
| FR-060 | Liste des dirigeants | ✅ |
| FR-061 | Liste des dirigeants | ✅ |
| FR-062 | Fiche entreprise | ✅ |
| FR-063 | Fiche entreprise | ✅ |
| FR-064 | Liste des entreprises, Import des entreprises | ✅ |
| FR-065 | Liste des listes, Fiche liste | ✅ |
| FR-066 | Liste des listes, Fiche liste | ✅ |
| FR-067 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-068 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-069 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-070 | Fiche liste | ✅ |
| FR-071 | Fiche liste | ✅ |
| FR-072 | Fiche liste | ✅ |
| FR-073 | Liste des listes, Fiche objectif | ✅ |
| FR-074 | Fiche liste | ✅ |
| FR-075 | Liste des entreprises, Liste des dirigeants, Liste des tâches, Liste des objectifs, Liste des listes | ✅ |
| FR-076 | Fiche entreprise, Fiche dirigeant | ✅ |
| FR-077 | Layout général (sidebar) | ✅ |
