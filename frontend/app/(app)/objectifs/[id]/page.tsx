"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { Priorite, Statut, type Objectif, type Tache } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"
import { StatusBadge } from "@/components/ui/StatusBadge"

const STATUT_LABELS: Record<Statut, string> = {
  [Statut.A_FAIRE]: "À faire",
  [Statut.EN_COURS]: "En cours",
  [Statut.TERMINE]: "Terminé",
  [Statut.ANNULE]: "Annulé",
}

export default function ObjectifPage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = use(params)
  const { fetcher } = useAuth()
  const router = useRouter()

  const [objectif, setObjectif] = useState<Objectif | null>(null)
  const [taches, setTaches] = useState<Tache[]>([])
  const [form, setForm] = useState({ titre: "", statut: Statut.A_FAIRE as Statut, priorite: Priorite.MOYENNE as Priorite })
  const [accessDenied, setAccessDenied] = useState(false)

  useEffect(() => {
    async function load() {
      try {
        const data = await fetcher<Objectif>(`/objectifs/${id}`)
        setObjectif(data)
        setForm({ titre: data.titre, statut: data.statut, priorite: data.priorite })
        setTaches((await fetcher<{ items: Tache[] }>(`/taches/?objectif_id=${id}&size=100`)).items)
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
      }
    }
    load()
  }, [id, fetcher])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const updated = await fetcher<Objectif>(`/objectifs/${id}`, {
      method: "PATCH",
      body: { titre: form.titre, statut: form.statut, priorite: form.priorite },
    })
    setObjectif(updated)
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer l'objectif "${objectif?.titre}" ?`)) return
    await fetcher(`/objectifs/${id}`, { method: "DELETE" })
    router.push("/objectifs")
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cet objectif.</p>
  }

  if (!objectif) return <p className="text-sm text-gray-500">Chargement…</p>

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">{objectif.titre}</h1>
        <Button variant="danger" onClick={handleDelete}>Supprimer</Button>
      </div>

      <form onSubmit={handleSubmit} className="card grid max-w-md grid-cols-2 gap-3">
        <TextField
          id="titre"
          label="Titre"
          required
          value={form.titre}
          onChange={(e) => setForm({ ...form, titre: e.target.value })}
        />
        <SelectField
          id="statut"
          label="Statut"
          value={form.statut}
          onChange={(e) => setForm({ ...form, statut: e.target.value as Statut })}
        >
          {Object.values(Statut).map((s) => (
            <option key={s} value={s}>
              {STATUT_LABELS[s]}
            </option>
          ))}
        </SelectField>
        <div className="col-span-2">
          <Button type="submit">Enregistrer</Button>
        </div>
      </form>

      <section className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Tâches rattachées</h2>
          <Link href={`/taches?objectif_id=${id}`} className="text-sm text-indigo-600 hover:underline">
            Voir dans Tâches
          </Link>
        </div>
        <ul className="flex flex-col gap-2">
          {taches.map((t) => (
            <li key={t.id} className="flex items-center gap-2 text-sm">
              {t.titre} <StatusBadge statut={t.statut} />
            </li>
          ))}
          {taches.length === 0 && <p className="text-sm text-gray-500">Aucune tâche rattachée.</p>}
        </ul>
      </section>
    </div>
  )
}
