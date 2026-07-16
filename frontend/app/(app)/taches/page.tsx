"use client"

import { useCallback, useEffect, useState } from "react"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import {
  Priorite,
  Statut,
  type Entreprise,
  type Objectif,
  type PaginatedResponse,
  type Tache,
} from "@/lib/types"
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

type TacheForm = {
  titre: string
  description: string
  statut: Statut
  priorite: Priorite
  date_echeance: string
  entreprise_id: string
  objectif_id: string
}

const EMPTY_FORM: TacheForm = {
  titre: "",
  description: "",
  statut: Statut.A_FAIRE,
  priorite: Priorite.MOYENNE,
  date_echeance: "",
  entreprise_id: "",
  objectif_id: "",
}

function tacheToForm(t: Tache): TacheForm {
  return {
    titre: t.titre,
    description: t.description ?? "",
    statut: t.statut,
    priorite: t.priorite,
    date_echeance: t.date_echeance ?? "",
    entreprise_id: t.entreprise_id != null ? String(t.entreprise_id) : "",
    objectif_id: t.objectif_id != null ? String(t.objectif_id) : "",
  }
}

export default function TachesPage() {
  const { fetcher } = useAuth()
  const searchParams = useSearchParams()
  const objectifFilter = searchParams.get("objectif_id")
  const entrepriseFilter = searchParams.get("entreprise_id")

  const [data, setData] = useState<PaginatedResponse<Tache> | null>(null)
  const [entreprises, setEntreprises] = useState<Entreprise[]>([])
  const [objectifs, setObjectifs] = useState<Objectif[]>([])
  const [statutFilter, setStatutFilter] = useState("")
  const [prioriteFilter, setPrioriteFilter] = useState("")
  const [page, setPage] = useState(1)
  const [sortBy, setSortBy] = useState("created_at")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc")
  const [editingTache, setEditingTache] = useState<Tache | null>(null)
  const [form, setForm] = useState<TacheForm>(EMPTY_FORM)
  const [panelOpen, setPanelOpen] = useState(false)

  const load = useCallback(() => {
    const params = new URLSearchParams({
      page: String(page),
      size: "20",
      sort_by: sortBy,
      sort_order: sortOrder,
    })
    if (statutFilter) params.set("statut", statutFilter)
    if (prioriteFilter) params.set("priorite", prioriteFilter)
    if (objectifFilter) params.set("objectif_id", objectifFilter)
    if (entrepriseFilter) params.set("entreprise_id", entrepriseFilter)
    fetcher<PaginatedResponse<Tache>>(`/taches/?${params.toString()}`)
      .then(setData)
      .catch(() => undefined)
  }, [fetcher, page, sortBy, sortOrder, statutFilter, prioriteFilter, objectifFilter, entrepriseFilter])

  useEffect(() => {
    load()
    fetcher<PaginatedResponse<Entreprise>>("/entreprises/?size=100")
      .then((r) => setEntreprises(r.items))
      .catch(() => undefined)
    fetcher<PaginatedResponse<Objectif>>("/objectifs/?size=100")
      .then((r) => setObjectifs(r.items))
      .catch(() => undefined)
  }, [load, fetcher])

  function handleSort(field: string, order: "asc" | "desc") {
    setSortBy(field)
    setSortOrder(order)
    setPage(1)
  }

  function openCreate() {
    setEditingTache(null)
    setForm(EMPTY_FORM)
    setPanelOpen(true)
  }

  function openEdit(tache: Tache) {
    setEditingTache(tache)
    setForm(tacheToForm(tache))
    setPanelOpen(true)
  }

  function closePanel() {
    setPanelOpen(false)
    setEditingTache(null)
    setForm(EMPTY_FORM)
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload = {
      titre: form.titre,
      description: form.description || null,
      statut: form.statut,
      priorite: form.priorite,
      date_echeance: form.date_echeance || null,
      entreprise_id: form.entreprise_id ? Number(form.entreprise_id) : null,
      objectif_id: form.objectif_id ? Number(form.objectif_id) : null,
    }
    if (editingTache) {
      await fetcher(`/taches/${editingTache.id}`, { method: "PATCH", body: payload })
    } else {
      await fetcher("/taches/", { method: "POST", body: payload })
    }
    closePanel()
    load()
  }

  async function handleDelete(tache: Tache) {
    if (!window.confirm(`Supprimer la tâche "${tache.titre}" ?`)) return
    await fetcher(`/taches/${tache.id}`, { method: "DELETE" })
    load()
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Tâches</h1>
        <Button onClick={openCreate}>Nouvelle tâche</Button>
      </div>

      <div className="flex gap-3">
        <SelectField id="filter-statut" label="Statut" value={statutFilter} onChange={(e) => { setStatutFilter(e.target.value); setPage(1) }}>
          <option value="">Tous</option>
          {Object.values(Statut).map((s) => <option key={s} value={s}>{STATUT_LABELS[s]}</option>)}
        </SelectField>
        <SelectField id="filter-priorite" label="Priorité" value={prioriteFilter} onChange={(e) => { setPrioriteFilter(e.target.value); setPage(1) }}>
          <option value="">Toutes</option>
          {Object.values(Priorite).map((p) => <option key={p} value={p}>{PRIORITE_LABELS[p]}</option>)}
        </SelectField>
      </div>

      {panelOpen && (
        <form onSubmit={handleSubmit} className="card grid max-w-2xl grid-cols-2 gap-3">
          <h2 className="col-span-2 text-base font-semibold">
            {editingTache ? "Modifier la tâche" : "Nouvelle tâche"}
          </h2>
          <TextField id="titre" label="Titre" required value={form.titre} onChange={(e) => setForm({ ...form, titre: e.target.value })} />
          <TextField id="date_echeance" label="Échéance" type="date" value={form.date_echeance} onChange={(e) => setForm({ ...form, date_echeance: e.target.value })} />
          <SelectField id="statut" label="Statut" value={form.statut} onChange={(e) => setForm({ ...form, statut: e.target.value as Statut })}>
            {Object.values(Statut).map((s) => <option key={s} value={s}>{STATUT_LABELS[s]}</option>)}
          </SelectField>
          <SelectField id="priorite" label="Priorité" value={form.priorite} onChange={(e) => setForm({ ...form, priorite: e.target.value as Priorite })}>
            {Object.values(Priorite).map((p) => <option key={p} value={p}>{PRIORITE_LABELS[p]}</option>)}
          </SelectField>
          <SelectField id="entreprise_id" label="Entreprise (optionnel)" value={form.entreprise_id} onChange={(e) => setForm({ ...form, entreprise_id: e.target.value })}>
            <option value="">—</option>
            {entreprises.map((e) => <option key={e.id} value={e.id}>{e.nom}</option>)}
          </SelectField>
          <SelectField id="objectif_id" label="Objectif (optionnel)" value={form.objectif_id} onChange={(e) => setForm({ ...form, objectif_id: e.target.value })}>
            <option value="">—</option>
            {objectifs.map((o) => <option key={o.id} value={o.id}>{o.titre}</option>)}
          </SelectField>
          <div className="col-span-2 flex gap-2">
            <Button type="submit">{editingTache ? "Enregistrer" : "Créer"}</Button>
            <Button type="button" variant="secondary" onClick={closePanel}>Annuler</Button>
          </div>
        </form>
      )}

      <div className="card overflow-x-auto">
        <table className="table-base">
          <thead>
            <tr>
              <SortableHeader label="Titre" field="titre" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Statut" field="statut" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Priorité" field="priorite" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Échéance" field="date_echeance" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((t) => (
              <tr key={t.id} className="cursor-pointer hover:bg-gray-50" onClick={() => openEdit(t)}>
                <td>{t.titre}</td>
                <td><StatusBadge statut={t.statut} /></td>
                <td>{PRIORITE_LABELS[t.priorite]}</td>
                <td>{t.date_echeance ?? "—"}</td>
                <td>
                  <Button variant="danger" onClick={(e) => { e.stopPropagation(); handleDelete(t) }}>Supprimer</Button>
                </td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr><td colSpan={5} className="text-center text-gray-500">Aucune tâche.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={setPage} />}
    </div>
  )
}
