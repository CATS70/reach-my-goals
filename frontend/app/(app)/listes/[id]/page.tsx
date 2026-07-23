"use client"

import { useEffect, useState, use } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { TargetType, type Liste, type ListeItem, type Objectif, type PaginatedResponse } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"

const CIBLE_LABELS: Record<TargetType, string> = {
  [TargetType.ENTREPRISE]: "Entreprise",
  [TargetType.DIRIGEANT]: "Dirigeant",
}

function cibleHref(item: ListeItem): string {
  return item.cible_type === TargetType.ENTREPRISE ? `/entreprises/${item.cible_id}` : `/dirigeants/${item.cible_id}`
}

export default function ListePage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = use(params)
  const { fetcher } = useAuth()
  const router = useRouter()

  const [liste, setListe] = useState<Liste | null>(null)
  const [items, setItems] = useState<ListeItem[]>([])
  const [objectifs, setObjectifs] = useState<Objectif[]>([])
  const [form, setForm] = useState({ nom: "", objectif_id: "" })
  const [duplicateObjectifId, setDuplicateObjectifId] = useState("")
  const [duplicating, setDuplicating] = useState(false)
  const [accessDenied, setAccessDenied] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [removeError, setRemoveError] = useState<string | null>(null)
  const [duplicateError, setDuplicateError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        const data = await fetcher<Liste>(`/listes/${id}`)
        setListe(data)
        setForm({ nom: data.nom, objectif_id: data.objectif_id != null ? String(data.objectif_id) : "" })
        setItems(await fetcher<ListeItem[]>(`/listes/${id}/items`))
        setObjectifs((await fetcher<PaginatedResponse<Objectif>>("/objectifs/?size=100")).items)
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) setAccessDenied(true)
        else setLoadError(err instanceof ApiError ? err.message : "Impossible de charger la liste.")
      }
    }
    load()
  }, [id, fetcher])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitError(null)
    try {
      const updated = await fetcher<Liste>(`/listes/${id}`, {
        method: "PATCH",
        body: { nom: form.nom, objectif_id: form.objectif_id ? Number(form.objectif_id) : null },
      })
      setListe(updated)
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "L'enregistrement a échoué.")
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Supprimer la liste "${liste?.nom}" ?`)) return
    setDeleteError(null)
    try {
      await fetcher(`/listes/${id}`, { method: "DELETE" })
      router.push("/listes")
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
    }
  }

  async function handleRemoveItem(item: ListeItem) {
    setRemoveError(null)
    try {
      await fetcher(`/listes/${id}/items/${item.id}`, { method: "DELETE" })
      setItems((prev) => prev.filter((i) => i.id !== item.id))
    } catch (err) {
      setRemoveError(err instanceof ApiError ? err.message : "Le retrait a échoué.")
    }
  }

  async function handleDuplicate() {
    setDuplicateError(null)
    setDuplicating(true)
    try {
      const copie = await fetcher<Liste>(`/listes/${id}/duplicate`, {
        method: "POST",
        body: { objectif_id: duplicateObjectifId ? Number(duplicateObjectifId) : null },
      })
      router.push(`/listes/${copie.id}`)
    } catch (err) {
      setDuplicateError(err instanceof ApiError ? err.message : "La duplication a échoué.")
    } finally {
      setDuplicating(false)
    }
  }

  if (accessDenied) {
    return <p className="alert-error">Accès refusé : vous n’êtes pas propriétaire de cette liste.</p>
  }

  if (loadError) return <p className="alert-error">{loadError}</p>

  if (!liste) return <p className="text-sm text-gray-500">Chargement…</p>

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">{liste.nom}</h1>
        <Button variant="danger" onClick={handleDelete}>Supprimer</Button>
      </div>
      {deleteError && <p className="alert-error">{deleteError}</p>}

      <form onSubmit={handleSubmit} className="card grid max-w-md grid-cols-2 gap-3">
        <TextField id="nom" label="Nom" required value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} />
        <SelectField id="objectif_id" label="Objectif (optionnel)" value={form.objectif_id} onChange={(e) => setForm({ ...form, objectif_id: e.target.value })}>
          <option value="">—</option>
          {objectifs.map((o) => <option key={o.id} value={o.id}>{o.titre}</option>)}
        </SelectField>
        {submitError && <p className="alert-error col-span-2">{submitError}</p>}
        <div className="col-span-2"><Button type="submit">Enregistrer</Button></div>
      </form>

      <section className="flex flex-col gap-3">
        <h2 className="text-lg font-semibold">Éléments</h2>
        {removeError && <p className="alert-error">{removeError}</p>}
        <div className="card overflow-x-auto">
          <table className="table-base">
            <thead>
              <tr>
                <th>Type</th>
                <th>Nom</th>
                <th>Activité</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>{CIBLE_LABELS[item.cible_type]}</td>
                  <td>
                    <Link href={cibleHref(item)} className="text-indigo-600 hover:underline">
                      {item.cible_nom}
                    </Link>
                  </td>
                  <td>{item.activite ?? "—"}</td>
                  <td>
                    <Button variant="secondary" onClick={() => handleRemoveItem(item)}>Retirer</Button>
                  </td>
                </tr>
              ))}
              {items.length === 0 && (
                <tr><td colSpan={4} className="text-center text-gray-500">Aucun élément dans cette liste.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="text-lg font-semibold">Dupliquer vers un objectif</h2>
        <div className="flex items-end gap-3">
          <SelectField
            id="duplicate_objectif_id"
            label="Objectif cible (optionnel)"
            value={duplicateObjectifId}
            onChange={(e) => setDuplicateObjectifId(e.target.value)}
          >
            <option value="">—</option>
            {objectifs.map((o) => <option key={o.id} value={o.id}>{o.titre}</option>)}
          </SelectField>
          <Button type="button" variant="secondary" onClick={handleDuplicate} disabled={duplicating}>
            {duplicating ? "Duplication…" : "Dupliquer"}
          </Button>
        </div>
        {duplicateError && <p className="alert-error">{duplicateError}</p>}
      </section>
    </div>
  )
}
