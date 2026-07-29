"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { sendContextTokenToExtension } from "@/lib/chrome-extension"
import { formatAdresseComplete, openGoogleCalendarCreate } from "@/lib/googleCalendar"
import { TargetType, type ContextTokenResponse, type Dirigeant, type Entreprise, type Note } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { TextField } from "@/components/ui/Field"
import { NotesList } from "@/components/features/NotesList"
import { ListePickerModal } from "@/components/features/ListePickerModal"

export default function DirigeantPage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = use(params)
  const { fetcher } = useAuth()
  const router = useRouter()

  const [dirigeant, setDirigeant] = useState<Dirigeant | null>(null)
  const [entreprise, setEntreprise] = useState<Entreprise | null>(null)
  const [notes, setNotes] = useState<Note[]>([])
  const [form, setForm] = useState({ nom: "", fonction: "", telephone: "", email: "" })
  const [accessDenied, setAccessDenied] = useState(false)
  const [saving, setSaving] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [extensionError, setExtensionError] = useState<string | null>(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [addedToListe, setAddedToListe] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        const data = await fetcher<Dirigeant>(`/dirigeants/${id}`)
        setDirigeant(data)
        setForm({
          nom: data.nom,
          fonction: data.fonction ?? "",
          telephone: data.telephone ?? "",
          email: data.email ?? "",
        })
        setEntreprise(await fetcher<Entreprise>(`/entreprises/${data.entreprise_id}`))
        setNotes(await fetcher<Note[]>(`/dirigeants/${id}/notes`))
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
        else setLoadError(err instanceof ApiError ? err.message : "Impossible de charger le dirigeant.")
      }
    }
    load()
  }, [id, fetcher])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setSubmitError(null)
    try {
      const updated = await fetcher<Dirigeant>(`/dirigeants/${id}`, {
        method: "PATCH",
        body: {
          nom: form.nom,
          fonction: form.fonction || null,
          telephone: form.telephone || null,
          email: form.email || null,
        },
      })
      setDirigeant(updated)
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "L'enregistrement a échoué.")
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer le dirigeant "${dirigeant?.nom}" ?`)) return
    setDeleteError(null)
    try {
      await fetcher(`/dirigeants/${id}`, { method: "DELETE" })
      router.push(`/entreprises/${dirigeant?.entreprise_id}`)
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
    }
  }

  async function handleFetchSupplementaryInfo() {
    setExtensionError(null)
    try {
      const { token } = await fetcher<ContextTokenResponse>("/extension/context-token", {
        method: "POST",
        body: { target_type: "dirigeant", target_id: Number(id) },
      })
      sendContextTokenToExtension(token)
      window.open(`https://www.google.com/search?q=${encodeURIComponent(form.nom)}`, "_blank")
    } catch (err) {
      setExtensionError(err instanceof ApiError ? err.message : "Impossible de générer le lien vers l'extension.")
    }
  }

  function handleCreateRdv() {
    if (!dirigeant) return
    openGoogleCalendarCreate({
      text: `Rdv avec ${dirigeant.nom}`,
      location: entreprise ? formatAdresseComplete(entreprise) : null,
    })
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cette fiche.</p>
  }

  if (loadError) return <p className="alert-error">{loadError}</p>

  if (!dirigeant) return <p className="text-sm text-gray-500">Chargement…</p>

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between">
        <div>
        <Link href={`/entreprises/${dirigeant.entreprise_id}`} className="text-sm text-indigo-600 hover:underline">
          ← Retour à l’entreprise
        </Link>
        <h1 className="text-xl font-semibold">{dirigeant.nom}</h1>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={handleCreateRdv}>
            Créer un rendez-vous ↗
          </Button>
          <Button variant="secondary" onClick={() => { setAddedToListe(null); setPickerOpen(true) }}>
            Ajouter à une liste
          </Button>
          <Button variant="danger" onClick={handleDelete}>Supprimer</Button>
        </div>
      </div>
      {deleteError && <p className="alert-error">{deleteError}</p>}
      {addedToListe && <p className="alert-success">Ajouté à la liste «&nbsp;{addedToListe}&nbsp;».</p>}

      <form onSubmit={handleSubmit} className="card grid max-w-md grid-cols-2 gap-4">
        <TextField
          id="nom"
          label="Nom"
          required
          value={form.nom}
          onChange={(e) => setForm({ ...form, nom: e.target.value })}
        />
        <TextField
          id="fonction"
          label="Fonction"
          value={form.fonction}
          onChange={(e) => setForm({ ...form, fonction: e.target.value })}
        />
        <TextField
          id="telephone"
          label="Téléphone"
          value={form.telephone}
          onChange={(e) => setForm({ ...form, telephone: e.target.value })}
        />
        <TextField
          id="email"
          label="Email"
          type="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
        />
        {submitError && <p className="alert-error col-span-2">{submitError}</p>}
        <div className="col-span-2">
          <Button type="submit" disabled={saving}>
            Enregistrer
          </Button>
        </div>
      </form>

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
          targetType="dirigeant"
          targetId={Number(id)}
          onChange={setNotes}
        />
      </section>

      {pickerOpen && (
        <ListePickerModal
          cibleType={TargetType.DIRIGEANT}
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
