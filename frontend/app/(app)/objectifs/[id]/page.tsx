"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { Priorite, Statut, type Liste, type Objectif, type PaginatedResponse, type Tache } from "@/lib/types"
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
  const [listes, setListes] = useState<Liste[]>([])
  const [form, setForm] = useState({ titre: "", statut: Statut.A_FAIRE as Statut, priorite: Priorite.MOYENNE as Priorite })
  const [accessDenied, setAccessDenied] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        const data = await fetcher<Objectif>(`/objectifs/${id}`)
        setObjectif(data)
        setForm({ titre: data.titre, statut: data.statut, priorite: data.priorite })
        setTaches((await fetcher<{ items: Tache[] }>(`/taches/?objectif_id=${id}&size=100`)).items)
        setListes((await fetcher<PaginatedResponse<Liste>>(`/listes/?objectif_id=${id}&size=100`)).items)
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
        else setLoadError(err instanceof ApiError ? err.message : "Impossible de charger l'objectif.")
      }
    }
    load()
  }, [id, fetcher])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitError(null)
    try {
      const updated = await fetcher<Objectif>(`/objectifs/${id}`, {
        method: "PATCH",
        body: { titre: form.titre, statut: form.statut, priorite: form.priorite },
      })
      setObjectif(updated)
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "L'enregistrement a échoué.")
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer l'objectif "${objectif?.titre}" ?`)) return
    setDeleteError(null)
    try {
      await fetcher(`/objectifs/${id}`, { method: "DELETE" })
      router.push("/objectifs")
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
    }
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cet objectif.</p>
  }

  if (loadError) return <p className="alert-error">{loadError}</p>

  if (!objectif) return <p className="text-sm text-gray-500">Chargement…</p>

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">{objectif.titre}</h1>
        <Button variant="danger" onClick={handleDelete}>Supprimer</Button>
      </div>
      {deleteError && <p className="alert-error">{deleteError}</p>}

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
        {submitError && <p className="alert-error col-span-2">{submitError}</p>}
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

      <section className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Listes rattachées</h2>
          <Link href={`/listes?objectif_id=${id}`} className="text-sm text-indigo-600 hover:underline">
            Voir dans Listes
          </Link>
        </div>
        <ul className="flex flex-col gap-2">
          {listes.map((l) => (
            <li key={l.id} className="text-sm">
              <Link href={`/listes/${l.id}`} className="text-indigo-600 hover:underline">
                {l.nom}
              </Link>
            </li>
          ))}
          {listes.length === 0 && <p className="text-sm text-gray-500">Aucune liste rattachée.</p>}
        </ul>
      </section>
    </div>
  )
}
