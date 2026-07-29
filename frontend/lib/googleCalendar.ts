// Intégration Google Calendar minimale (FR-076, FR-077) : aucun appel API, aucun OAuth
// côté application — on construit une URL vers l'interface web standard de Google
// Calendar (ouverte dans un nouvel onglet), qui gère elle-même l'authentification via
// la session déjà connectée du navigateur. Le paramètre `action=TEMPLATE` sur
// `/calendar/render` est un mécanisme non documenté officiellement mais stable et
// largement utilisé pour pré-remplir un événement.
//
// L'URL de création ne peut PAS être embarquée en iframe dans reach-my-goals : Google
// renvoie `X-Frame-Options: SAMEORIGIN` sur `/calendar/render` (vérifié manuellement),
// contrairement au widget d'affichage `/calendar/embed` qui l'autorise mais exige en
// contrepartie un calendrier réglé "disponible publiquement" — inadapté à un agenda
// personnel. D'où le choix : lien externe, nouvel onglet, pas de vue intégrée.

const GOOGLE_CALENDAR_HOME_URL = "https://calendar.google.com/calendar/"

// Adresse, code postal et ville de l'entreprise concaténés pour le champ "lieu" du RDV
// (FR-076) — tous optionnels sur Entreprise, EC-019 : omis silencieusement si absents.
export function formatAdresseComplete(entreprise: {
  adresse: string | null
  code_postal: string | null
  ville: string | null
}): string | null {
  const parts = [entreprise.adresse, [entreprise.code_postal, entreprise.ville].filter(Boolean).join(" ")]
    .map((p) => p?.trim())
    .filter((p): p is string => Boolean(p))
  return parts.length > 0 ? parts.join(", ") : null
}

function toGoogleCalendarDate(date: Date): string {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z")
}

export function buildGoogleCalendarCreateUrl(params: {
  text: string
  location?: string | null
  start?: Date
  end?: Date
}): string {
  const start = params.start ?? new Date()
  const end = params.end ?? new Date(start.getTime() + 60 * 60 * 1000)
  const url = new URL("https://calendar.google.com/calendar/render")
  url.searchParams.set("action", "TEMPLATE")
  url.searchParams.set("text", params.text)
  url.searchParams.set("dates", `${toGoogleCalendarDate(start)}/${toGoogleCalendarDate(end)}`)
  if (params.location) url.searchParams.set("location", params.location)
  return url.toString()
}

export function openGoogleCalendarCreate(params: {
  text: string
  location?: string | null
  start?: Date
  end?: Date
}): void {
  window.open(buildGoogleCalendarCreateUrl(params), "_blank", "noopener,noreferrer")
}

export function openGoogleCalendarHome(): void {
  window.open(GOOGLE_CALENDAR_HOME_URL, "_blank", "noopener,noreferrer")
}
