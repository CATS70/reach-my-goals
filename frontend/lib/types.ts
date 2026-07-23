export const UserRole = {
  USER: "user",
  ADMIN: "admin",
} as const
export type UserRole = (typeof UserRole)[keyof typeof UserRole]

export const Statut = {
  A_FAIRE: "a_faire",
  EN_COURS: "en_cours",
  TERMINE: "termine",
  ANNULE: "annule",
} as const
export type Statut = (typeof Statut)[keyof typeof Statut]

export const Priorite = {
  BASSE: "basse",
  MOYENNE: "moyenne",
  HAUTE: "haute",
} as const
export type Priorite = (typeof Priorite)[keyof typeof Priorite]

export const TargetType = {
  ENTREPRISE: "entreprise",
  DIRIGEANT: "dirigeant",
} as const
export type TargetType = (typeof TargetType)[keyof typeof TargetType]

export interface User {
  id: number
  email: string
  name: string
  role: UserRole
  is_active: boolean
}

export interface Entreprise {
  id: number
  nom: string
  siren_siret: string
  adresse: string | null
  code_postal: string | null
  ville: string | null
  tranche_effectif: string | null
  code_naf: string | null
  activite: string | null
  telephone: string | null
  site_web: string | null
  owner_id: number
  created_at: string
}

export interface Dirigeant {
  id: number
  nom: string
  fonction: string | null
  telephone: string | null
  email: string | null
  entreprise_id: number
}

export interface DirigeantListItem extends Dirigeant {
  entreprise_nom: string
}

export const NoteOrigine = {
  MANUEL: "manuel",
  EXTENSION: "extension",
} as const
export type NoteOrigine = (typeof NoteOrigine)[keyof typeof NoteOrigine]

export interface Note {
  id: number
  contenu: string
  cible_type: TargetType
  cible_id: number
  origine: NoteOrigine
  url_source: string | null
  created_by_id: number
  created_at: string
}

export interface Tache {
  id: number
  titre: string
  description: string | null
  statut: Statut
  priorite: Priorite
  date_echeance: string | null
  entreprise_id: number | null
  objectif_id: number | null
  owner_id: number
}

export interface TacheListItem extends Tache {
  entreprise_nom: string | null
  objectif_titre: string | null
}

export interface Objectif {
  id: number
  titre: string
  description: string | null
  statut: Statut
  priorite: Priorite
  date_cible: string | null
  owner_id: number
}

export interface Liste {
  id: number
  nom: string
  objectif_id: number | null
  owner_id: number
}

export interface ListeListItem extends Liste {
  objectif_titre: string | null
  nb_elements: number
}

export interface ListeItem {
  id: number
  liste_id: number
  cible_type: TargetType
  cible_id: number
  cible_nom: string
  activite: string | null
  created_at: string
}

export interface StatutCount {
  statut: Statut
  count: number
}

export interface PrioriteCount {
  priorite: Priorite
  count: number
}

export interface EntrepriseActiviteCount {
  activite: string | null
  count: number
}

export interface EntrepriseTrancheGroup {
  tranche_effectif: string | null
  count: number
  activites: EntrepriseActiviteCount[]
}

export interface Dashboard {
  taches_par_statut: StatutCount[]
  taches_par_priorite: PrioriteCount[]
  objectifs_par_statut: StatutCount[]
  objectifs_par_priorite: PrioriteCount[]
  entreprises_par_tranche_et_activite: EntrepriseTrancheGroup[]
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

export interface ModeleImport {
  id: number
  nom: string
  mapping_colonnes: Record<string, string>
  delimiteur: string
}

export interface ImportJob {
  id: number
  status: "pending" | "processing" | "done" | "failed"
  total_rows: number
  success_count: number
  error_count: number
  created_at: string
  finished_at: string | null
}

export interface ImportRowError {
  id: number
  row_number: number
  raw_data: Record<string, string>
  reason: string
}

export interface EnrichmentJob {
  id: number
  status: "pending" | "processing" | "done" | "failed"
  total_entreprises: number
  success_count: number
  error_count: number
  created_at: string
  finished_at: string | null
}

export interface EnrichmentJobError {
  id: number
  entreprise_id: number
  entreprise_nom: string
  reason: string
}

export interface NotificationItem {
  type: "import" | "enrichment"
  id: number
  status: "pending" | "processing" | "done" | "failed"
  total: number
  success_count: number
  error_count: number
  created_at: string
  finished_at: string | null
}

export interface NotificationSummary {
  unacknowledged_count: number
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface ContextTokenResponse {
  token: string
}
