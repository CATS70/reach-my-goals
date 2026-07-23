"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { useUrlUpdate } from "@/lib/useUrlListState"
import { Priorite, Statut, type Objectif, type PaginatedResponse } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"
import { StatusBadge } from "@/components/ui/StatusBadge"

const STATUT_LABELS: Record<Statut, string> = {
  [Statut.A_FAIRE]: "À faire",
  [Statut.EN_COURS]: "En cours",
  [Statut.TERMINE]: "Terminé",
  [Statut.ANNULE]: "Annulé",
}

const PRIORITE_LABELS: Record<Priorite, string> = {
  [Priorite.BASSE]: "Basse",
  [Priorite.MOYENNE]: "Moyenne",
  [Priorite.HAUTE]: "Haute",
}

const EMPTY_FORM = {
  titre: "",
  description: "",
  statut: Statut.A_FAIRE as Statut,
  priorite: Priorite.MOYENNE as Priorite,
  date_cible: "",
}

export default function ObjectifsPage() {
  const { fetcher } = useAuth()
  const searchParams = useSearchParams()
  const update = useUrlUpdate()
  const [data, setData] = useState<PaginatedResponse<Objectif> | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [loadError, setLoadError] = useState<string | null>(null)

  // Source de vérité = URL (voir useUrlListState) : un retour navigateur depuis une
  // fiche objectif retrouve la liste dans son dernier état trié.
  const pageParam = Number(searchParams.get("page"))
  const page = Number.isInteger(pageParam) && pageParam > 0 ? pageParam : 1
  const sortBy = searchParams.get("sort_by") ?? "titre"
  const sortOrder = searchParams.get("sort_order") === "desc" ? "desc" : "asc"
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  // Fonction volontairement non mémoïsée : ses dépendances sont dérivées de l'URL à
  // chaque rendu, incompatibles avec la mémoïsation manuelle (voir entreprises/page.tsx).
  function load() {
    const params = new URLSearchParams({
      page: String(page),
      size: "20",
      sort_by: sortBy,
      sort_order: sortOrder,
    })
    fetcher<PaginatedResponse<Objectif>>(`/objectifs/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(err instanceof ApiError ? err.message : "Impossible de charger les objectifs."))
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher, page, sortBy, sortOrder])

  function handleSort(field: string, order: "asc" | "desc") {
    update({ sort_by: field, sort_order: order, page: null })
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitError(null)
    try {
      await fetcher("/objectifs/", {
        method: "POST",
        body: {
          titre: form.titre,
          description: form.description || null,
          statut: form.statut,
          priorite: form.priorite,
          date_cible: form.date_cible || null,
        },
      })
      setForm(EMPTY_FORM)
      setShowForm(false)
      load()
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "La création a échoué.")
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Objectifs</h1>
        <Button onClick={() => setShowForm((v) => !v)}>Nouvel objectif</Button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="card grid max-w-2xl grid-cols-2 gap-3">
          <TextField id="titre" label="Titre" required value={form.titre} onChange={(e) => setForm({ ...form, titre: e.target.value })} />
          <TextField id="date_cible" label="Date cible" type="date" value={form.date_cible} onChange={(e) => setForm({ ...form, date_cible: e.target.value })} />
          <SelectField id="statut" label="Statut" value={form.statut} onChange={(e) => setForm({ ...form, statut: e.target.value as Statut })}>
            {Object.values(Statut).map((s) => <option key={s} value={s}>{STATUT_LABELS[s]}</option>)}
          </SelectField>
          <SelectField id="priorite" label="Priorité" value={form.priorite} onChange={(e) => setForm({ ...form, priorite: e.target.value as Priorite })}>
            {Object.values(Priorite).map((p) => <option key={p} value={p}>{PRIORITE_LABELS[p]}</option>)}
          </SelectField>
          {submitError && <p className="alert-error col-span-2">{submitError}</p>}
          <div className="col-span-2"><Button type="submit">Créer</Button></div>
        </form>
      )}

      {loadError && <p className="alert-error">{loadError}</p>}
      {deleteError && <p className="alert-error">{deleteError}</p>}

      <div className="card overflow-x-auto">
        <table className="table-base">
          <thead>
            <tr>
              <SortableHeader label="Titre" field="titre" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Statut" field="statut" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Priorité" field="priorite" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Date cible" field="date_cible" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((o) => (
              <tr key={o.id} className="hover:bg-gray-50">
                <td><Link href={`/objectifs/${o.id}`} className="font-medium text-indigo-600 hover:underline">{o.titre}</Link></td>
                <td><StatusBadge statut={o.statut} /></td>
                <td>{PRIORITE_LABELS[o.priorite]}</td>
                <td>{o.date_cible ?? "—"}</td>
                <td>
                  <Button variant="danger" onClick={async () => {
                    if (!window.confirm(`Supprimer l'objectif "${o.titre}" ?`)) return
                    setDeleteError(null)
                    try {
                      await fetcher(`/objectifs/${o.id}`, { method: "DELETE" })
                      load()
                    } catch (err) {
                      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
                    }
                  }}>Supprimer</Button>
                </td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr><td colSpan={5} className="text-center text-gray-500">Aucun objectif.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={(p) => update({ page: String(p) })} />}
    </div>
  )
}
