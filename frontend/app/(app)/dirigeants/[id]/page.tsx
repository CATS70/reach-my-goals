"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { sendContextTokenToExtension } from "@/lib/chrome-extension"
import type { ContextTokenResponse, Dirigeant, Note } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { TextField } from "@/components/ui/Field"
import { NotesList } from "@/components/features/NotesList"

export default function DirigeantPage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = use(params)
  const { fetcher } = useAuth()
  const router = useRouter()

  const [dirigeant, setDirigeant] = useState<Dirigeant | null>(null)
  const [notes, setNotes] = useState<Note[]>([])
  const [form, setForm] = useState({ nom: "", fonction: "", telephone: "", email: "" })
  const [accessDenied, setAccessDenied] = useState(false)
  const [saving, setSaving] = useState(false)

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
        setNotes(await fetcher<Note[]>(`/dirigeants/${id}/notes`))
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
      }
    }
    load()
  }, [id, fetcher])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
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
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer le dirigeant "${dirigeant?.nom}" ?`)) return
    await fetcher(`/dirigeants/${id}`, { method: "DELETE" })
    router.push(`/entreprises/${dirigeant?.entreprise_id}`)
  }

  async function handleFetchSupplementaryInfo() {
    const { token } = await fetcher<ContextTokenResponse>("/extension/context-token", {
      method: "POST",
      body: { target_type: "dirigeant", target_id: Number(id) },
    })
    sendContextTokenToExtension(token)
    window.open(`https://www.google.com/search?q=${encodeURIComponent(form.nom)}`, "_blank")
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cette fiche.</p>
  }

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
        <Button variant="danger" onClick={handleDelete}>Supprimer</Button>
      </div>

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
        <NotesList
          notes={notes}
          targetType="dirigeant"
          targetId={Number(id)}
          onChange={setNotes}
        />
      </section>
    </div>
  )
}
