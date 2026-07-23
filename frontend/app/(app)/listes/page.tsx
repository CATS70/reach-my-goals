"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { useUrlUpdate } from "@/lib/useUrlListState"
import { type ListeListItem, type Objectif, type PaginatedResponse } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

const EMPTY_FORM = { nom: "", objectif_id: "" }

export default function ListesPage() {
  const { fetcher } = useAuth()
  const searchParams = useSearchParams()
  const update = useUrlUpdate()
  const objectifFilter = searchParams.get("objectif_id")
  const [data, setData] = useState<PaginatedResponse<ListeListItem> | null>(null)
  const [objectifs, setObjectifs] = useState<Objectif[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [loadError, setLoadError] = useState<string | null>(null)

  // Source de vérité = URL (voir useUrlListState) : un retour navigateur depuis une
  // fiche liste retrouve la liste dans son dernier état trié/filtré.
  const search = searchParams.get("q") ?? ""
  const pageParam = Number(searchParams.get("page"))
  const page = Number.isInteger(pageParam) && pageParam > 0 ? pageParam : 1
  const sortBy = searchParams.get("sort_by") ?? "nom"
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
    if (search) params.set("q", search)
    if (objectifFilter) params.set("objectif_id", objectifFilter)
    fetcher<PaginatedResponse<ListeListItem>>(`/listes/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(err instanceof ApiError ? err.message : "Impossible de charger les listes."))
  }

  useEffect(() => {
    load()
    fetcher<PaginatedResponse<Objectif>>("/objectifs/?size=100").then((r) => setObjectifs(r.items))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher, page, sortBy, sortOrder, search, objectifFilter])

  function handleSort(field: string, order: "asc" | "desc") {
    update({ sort_by: field, sort_order: order, page: null })
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitError(null)
    try {
      await fetcher("/listes/", {
        method: "POST",
        body: { nom: form.nom, objectif_id: form.objectif_id ? Number(form.objectif_id) : null },
      })
      setForm(EMPTY_FORM)
      setShowForm(false)
      load()
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "La création a échoué.")
    }
  }

  async function handleDelete(liste: ListeListItem) {
    if (!window.confirm(`Supprimer la liste "${liste.nom}" ?`)) return
    setDeleteError(null)
    try {
      await fetcher(`/listes/${liste.id}`, { method: "DELETE" })
      load()
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "La suppression a échoué.")
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Listes</h1>
        <Button onClick={() => setShowForm((v) => !v)}>Nouvelle liste</Button>
      </div>

      <TextField
        id="search"
        label="Rechercher par nom"
        value={search}
        onChange={(e) => update({ q: e.target.value || null, page: null })}
      />

      {showForm && (
        <form onSubmit={handleSubmit} className="card grid max-w-md grid-cols-2 gap-3">
          <TextField id="nom" label="Nom" required value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} />
          <SelectField id="objectif_id" label="Objectif (optionnel)" value={form.objectif_id} onChange={(e) => setForm({ ...form, objectif_id: e.target.value })}>
            <option value="">—</option>
            {objectifs.map((o) => <option key={o.id} value={o.id}>{o.titre}</option>)}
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
              <SortableHeader label="Nom" field="nom" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Objectif" field="objectif_titre" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Éléments" field="nb_elements" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((liste) => (
              <tr key={liste.id} className="hover:bg-gray-50">
                <td>
                  <Link href={`/listes/${liste.id}`} className="font-medium text-indigo-600 hover:underline">
                    {liste.nom}
                  </Link>
                </td>
                <td>{liste.objectif_titre ?? "—"}</td>
                <td>{liste.nb_elements}</td>
                <td>
                  <Button variant="danger" onClick={() => handleDelete(liste)}>Supprimer</Button>
                </td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr><td colSpan={4} className="text-center text-gray-500">Aucune liste.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={(p) => update({ page: String(p) })} />}
    </div>
  )
}
