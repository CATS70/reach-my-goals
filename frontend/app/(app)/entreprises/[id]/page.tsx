"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { sendContextTokenToExtension } from "@/lib/chrome-extension"
import { formatAdresseComplete, openGoogleCalendarCreate } from "@/lib/googleCalendar"
import { TargetType, type ContextTokenResponse, type Dirigeant, type Entreprise, type Note, type Tache } from "@/lib/types"
import { TRANCHES_EFFECTIF } from "@/lib/tranche-effectif"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"
import { NotesList } from "@/components/features/NotesList"
import { StatusBadge } from "@/components/ui/StatusBadge"
import { ListePickerModal } from "@/components/features/ListePickerModal"

type FormState = {
  nom: string
  siren_siret: string
  adresse: string
  code_postal: string
  ville: string
  tranche_effectif: string
  code_naf: string
  activite: string
  telephone: string
  site_web: string
}

const EMPTY_FORM: FormState = {
  nom: "",
  siren_siret: "",
  adresse: "",
  code_postal: "",
  ville: "",
  tranche_effectif: "",
  code_naf: "",
  activite: "",
  telephone: "",
  site_web: "",
}

export default function EntreprisePage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = use(params)
  const isNew = id === "nouveau"
  const router = useRouter()
  const { fetcher } = useAuth()

  const [form, setForm] = useState<FormState>(EMPTY_FORM)
  const [entreprise, setEntreprise] = useState<Entreprise | null>(null)
  const [dirigeants, setDirigeants] = useState<Dirigeant[]>([])
  const [notes, setNotes] = useState<Note[]>([])
  const [taches, setTaches] = useState<Tache[]>([])
  const [accessDenied, setAccessDenied] = useState(false)
  const [saving, setSaving] = useState(false)
  const [enriching, setEnriching] = useState(false)
  const [enrichError, setEnrichError] = useState<string | null>(null)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [showDirigeantForm, setShowDirigeantForm] = useState(false)
  const [dirigeantForm, setDirigeantForm] = useState({ nom: "", fonction: "", telephone: "", email: "" })
  const [loadError, setLoadError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [addDirigeantError, setAddDirigeantError] = useState<string | null>(null)
  const [extensionError, setExtensionError] = useState<string | null>(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [addedToListe, setAddedToListe] = useState<string | null>(null)

  useEffect(() => {
    if (isNew) return

    async function loadAll(entrepriseId: string) {
      try {
        const data = await fetcher<Entreprise>(`/entreprises/${entrepriseId}`)
        setEntreprise(data)
        setForm({
          nom: data.nom,
          siren_siret: data.siren_siret,
          adresse: data.adresse ?? "",
          code_postal: data.code_postal ?? "",
          ville: data.ville ?? "",
          tranche_effectif: data.tranche_effectif ?? "",
          code_naf: data.code_naf ?? "",
          activite: data.activite ?? "",
          telephone: data.telephone ?? "",
          site_web: data.site_web ?? "",
        })
        const [dirigeantsData, notesData, tachesData] = await Promise.all([
          fetcher<Dirigeant[]>(`/entreprises/${entrepriseId}/dirigeants`),
          fetcher<Note[]>(`/entreprises/${entrepriseId}/notes`),
          fetcher<{ items: Tache[] }>(`/taches/?entreprise_id=${entrepriseId}&size=100`).then((r) => r.items),
        ])
        setDirigeants(dirigeantsData)
        setNotes(notesData)
        setTaches(tachesData)
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
        else setLoadError(err instanceof ApiError ? err.message : "Impossible de charger la fiche entreprise.")
      }
    }
    loadAll(id)
  }, [id, isNew]) // eslint-disable-line react-hooks/exhaustive-deps

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationError(null)
    setSaving(true)
    const payload = {
      nom: form.nom,
      siren_siret: form.siren_siret,
      adresse: form.adresse || null,
      code_postal: form.code_postal || null,
      ville: form.ville || null,
      tranche_effectif: form.tranche_effectif || null,
      code_naf: form.code_naf || null,
      activite: form.activite || null,
      telephone: form.telephone || null,
      site_web: form.site_web || null,
    }
    try {
      if (isNew) {
        const created = await fetcher<Entreprise>("/entreprises/", { method: "POST", body: payload })
        router.push(`/entreprises/${created.id}`)
      } else {
        const updated = await fetcher<Entreprise>(`/entreprises/${id}`, { method: "PATCH", body: payload })
        setEntreprise(updated)
      }
    } catch (err) {
      setValidationError(err instanceof ApiError ? err.message : "Erreur de validation")
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer l'entreprise "${entreprise?.nom}" et toutes ses données liées ?`)) return
    setDeleteError(null)
    try {
      await fetcher(`/entreprises/${id}`, { method: "DELETE" })
      router.push("/entreprises")
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
    }
  }

  async function handleRefreshDirigeants() {
    setEnriching(true)
    setEnrichError(null)
    try {
      const created = await fetcher<Dirigeant[]>(`/entreprises/${id}/refresh-dirigeants`, { method: "POST" })
      if (created.length > 0) {
        setDirigeants((prev) => [...prev, ...created])
      } else {
        setEnrichError("Aucun nouveau dirigeant trouvé.")
      }
    } catch (err) {
      setEnrichError(err instanceof ApiError ? err.message : "Service indisponible, réessayez plus tard.")
    } finally {
      setEnriching(false)
    }
  }

  async function handleAddDirigeant(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAddDirigeantError(null)
    try {
      const created = await fetcher<Dirigeant>(`/entreprises/${id}/dirigeants`, {
        method: "POST",
        body: {
          nom: dirigeantForm.nom,
          fonction: dirigeantForm.fonction || null,
          telephone: dirigeantForm.telephone || null,
          email: dirigeantForm.email || null,
        },
      })
      setDirigeants((prev) => [...prev, created])
      setShowDirigeantForm(false)
      setDirigeantForm({ nom: "", fonction: "", telephone: "", email: "" })
    } catch (err) {
      setAddDirigeantError(err instanceof ApiError ? err.message : "L'ajout du dirigeant a échoué.")
    }
  }

  async function handleFetchSupplementaryInfo() {
    setExtensionError(null)
    try {
      const { token } = await fetcher<ContextTokenResponse>("/extension/context-token", {
        method: "POST",
        body: { target_type: "entreprise", target_id: Number(id) },
      })
      sendContextTokenToExtension(token)
      window.open(`https://www.google.com/search?q=${encodeURIComponent(form.nom + " " + form.siren_siret)}`, "_blank")
    } catch (err) {
      setExtensionError(err instanceof ApiError ? err.message : "Impossible de générer le lien vers l'extension.")
    }
  }

  function handleCreateRdv() {
    if (!entreprise) return
    openGoogleCalendarCreate({
      text: `Rdv Entreprise ${entreprise.nom}`,
      location: formatAdresseComplete(entreprise),
    })
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cette fiche.</p>
  }

  return (
    <div className="flex flex-col gap-6">
      {loadError && <p className="alert-error">{loadError}</p>}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">{isNew ? "Nouvelle entreprise" : entreprise?.nom ?? "…"}</h1>
        {!isNew && (
          <div className="flex gap-2">
            <Button variant="secondary" onClick={handleCreateRdv}>
              Créer un rendez-vous ↗
            </Button>
            <Button variant="secondary" onClick={() => { setAddedToListe(null); setPickerOpen(true) }}>
              Ajouter à une liste
            </Button>
            <Button variant="danger" onClick={handleDelete}>
              Supprimer
            </Button>
          </div>
        )}
      </div>
      {deleteError && <p className="alert-error">{deleteError}</p>}
      {addedToListe && <p className="alert-success">Ajouté à la liste «&nbsp;{addedToListe}&nbsp;».</p>}

      <form onSubmit={handleSubmit} className="card grid max-w-xl grid-cols-2 gap-4">
        <TextField
          id="nom"
          label="Nom"
          required
          value={form.nom}
          onChange={(e) => setForm({ ...form, nom: e.target.value })}
        />
        <TextField
          id="siren_siret"
          label="SIREN/SIRET"
          required
          value={form.siren_siret}
          onChange={(e) => setForm({ ...form, siren_siret: e.target.value })}
        />
        <TextField
          id="adresse"
          label="Adresse"
          value={form.adresse}
          onChange={(e) => setForm({ ...form, adresse: e.target.value })}
        />
        <TextField
          id="code_postal"
          label="Code postal"
          value={form.code_postal}
          onChange={(e) => setForm({ ...form, code_postal: e.target.value })}
        />
        <TextField
          id="ville"
          label="Ville"
          value={form.ville}
          onChange={(e) => setForm({ ...form, ville: e.target.value })}
        />
        <SelectField
          id="tranche_effectif"
          label="Tranche d'effectif"
          value={form.tranche_effectif}
          onChange={(e) => setForm({ ...form, tranche_effectif: e.target.value })}
        >
          <option value="">—</option>
          {TRANCHES_EFFECTIF.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </SelectField>
        <TextField
          id="activite"
          label="Activité"
          value={form.activite}
          onChange={(e) => setForm({ ...form, activite: e.target.value })}
        />
        <TextField
          id="code_naf"
          label="Code NAF"
          placeholder="ex. 43.22A"
          value={form.code_naf}
          onChange={(e) => setForm({ ...form, code_naf: e.target.value })}
        />
        <TextField
          id="telephone"
          label="Téléphone"
          value={form.telephone}
          onChange={(e) => setForm({ ...form, telephone: e.target.value })}
        />
        <TextField
          id="site_web"
          label="Site web"
          value={form.site_web}
          onChange={(e) => setForm({ ...form, site_web: e.target.value })}
        />
        {validationError && <p className="alert-error col-span-2">{validationError}</p>}
        <div className="col-span-2">
          <Button type="submit" disabled={saving}>
            {isNew ? "Créer" : "Enregistrer"}
          </Button>
        </div>
      </form>

      {!isNew && (
        <>
          <section className="flex flex-col gap-3">
            <div className="flex items-center gap-3">
              <h2 className="text-lg font-semibold">Dirigeants</h2>
              <Button variant="secondary" onClick={handleRefreshDirigeants} disabled={enriching}>
                {enriching ? "Récupération…" : "Récupérer les dirigeants"}
              </Button>
              <Button variant="secondary" onClick={() => setShowDirigeantForm((v) => !v)}>
                Ajouter un dirigeant
              </Button>
            </div>
            {enrichError && <p className="alert-error">{enrichError}</p>}
            {addDirigeantError && <p className="alert-error">{addDirigeantError}</p>}

            {showDirigeantForm && (
              <form onSubmit={handleAddDirigeant} className="card grid max-w-md grid-cols-2 gap-3">
                <TextField
                  id="d_nom"
                  label="Nom"
                  required
                  value={dirigeantForm.nom}
                  onChange={(e) => setDirigeantForm({ ...dirigeantForm, nom: e.target.value })}
                />
                <TextField
                  id="d_fonction"
                  label="Fonction"
                  value={dirigeantForm.fonction}
                  onChange={(e) => setDirigeantForm({ ...dirigeantForm, fonction: e.target.value })}
                />
                <TextField
                  id="d_telephone"
                  label="Téléphone"
                  value={dirigeantForm.telephone}
                  onChange={(e) => setDirigeantForm({ ...dirigeantForm, telephone: e.target.value })}
                />
                <TextField
                  id="d_email"
                  label="Email"
                  type="email"
                  value={dirigeantForm.email}
                  onChange={(e) => setDirigeantForm({ ...dirigeantForm, email: e.target.value })}
                />
                <div className="col-span-2">
                  <Button type="submit">Ajouter</Button>
                </div>
              </form>
            )}

            <ul className="flex flex-col gap-1">
              {dirigeants.map((d) => (
                <li key={d.id}>
                  <Link href={`/dirigeants/${d.id}`} className="text-sm text-indigo-600 hover:underline">
                    {d.nom}
                  </Link>
                  {d.fonction && <span className="text-sm text-gray-500"> — {d.fonction}</span>}
                </li>
              ))}
              {dirigeants.length === 0 && <p className="text-sm text-gray-500">Aucun dirigeant.</p>}
            </ul>
          </section>

          <section className="flex flex-col gap-3">
            <div className="flex items-center gap-3">
              <h2 className="text-lg font-semibold">Informations supplémentaires</h2>
              <Button variant="secondary" onClick={handleFetchSupplementaryInfo}>
                Récupérer des informations supplémentaires
              </Button>
            </div>
            {extensionError && <p className="alert-error">{extensionError}</p>}
            <NotesList
              notes={notes}
              targetType="entreprise"
              targetId={Number(id)}
              onChange={setNotes}
            />
          </section>

          <section className="flex flex-col gap-3">
            <h2 className="text-lg font-semibold">Tâches liées</h2>
            <ul className="flex flex-col gap-2">
              {taches.map((t) => (
                <li key={t.id} className="flex items-center gap-2 text-sm">
                  {t.titre} <StatusBadge statut={t.statut} />
                </li>
              ))}
              {taches.length === 0 && <p className="text-sm text-gray-500">Aucune tâche liée.</p>}
            </ul>
          </section>
        </>
      )}

      {pickerOpen && (
        <ListePickerModal
          cibleType={TargetType.ENTREPRISE}
          cibleId={Number(id)}
          onClose={() => setPickerOpen(false)}
          onAdded={(nomListe) => {
            setAddedToListe(nomListe)
            setPickerOpen(false)
          }}
        />
      )}
    </div>
  )
}
