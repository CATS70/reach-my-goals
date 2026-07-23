"use client"

import { useEffect, useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { type ListeListItem, type Objectif, type PaginatedResponse, type TargetType } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

type Props = Readonly<{
  cibleType: TargetType
  cibleId: number
  onClose: () => void
  onAdded: (nomListe: string) => void
}>

const PAGE_SIZE = 10

// Le parent démonte ce composant à la fermeture (rendu conditionnel), donc l'état
// ci-dessous repart naturellement à neuf à chaque ouverture — pas besoin d'un effet
// de réinitialisation (même choix que EntreprisePickerModal).
export function ListePickerModal({ cibleType, cibleId, onClose, onAdded }: Props) {
  const { fetcher } = useAuth()
  const [data, setData] = useState<PaginatedResponse<ListeListItem> | null>(null)
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(1)
  const [sortBy, setSortBy] = useState("nom")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc")
  const [loadError, setLoadError] = useState<string | null>(null)
  const [addError, setAddError] = useState<string | null>(null)
  const [addingId, setAddingId] = useState<number | null>(null)

  const [objectifs, setObjectifs] = useState<Objectif[]>([])
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [newNom, setNewNom] = useState("")
  const [newObjectifId, setNewObjectifId] = useState("")
  const [creating, setCreating] = useState(false)

  useEffect(() => {
    const params = new URLSearchParams({
      page: String(page),
      size: String(PAGE_SIZE),
      sort_by: sortBy,
      sort_order: sortOrder,
    })
    if (search) params.set("q", search)
    fetcher<PaginatedResponse<ListeListItem>>(`/listes/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(err instanceof ApiError ? err.message : "Impossible de charger les listes."))
  }, [fetcher, page, sortBy, sortOrder, search])

  useEffect(() => {
    fetcher<PaginatedResponse<Objectif>>("/objectifs/?size=100").then((r) => setObjectifs(r.items))
  }, [fetcher])

  function handleSort(field: string, order: "asc" | "desc") {
    setSortBy(field)
    setSortOrder(order)
    setPage(1)
  }

  async function handlePick(liste: ListeListItem) {
    setAddError(null)
    setAddingId(liste.id)
    try {
      await fetcher(`/listes/${liste.id}/items`, {
        method: "POST",
        body: { cible_type: cibleType, cible_id: cibleId },
      })
      onAdded(liste.nom)
    } catch (err) {
      setAddError(err instanceof ApiError ? err.message : "L'ajout à la liste a échoué.")
    } finally {
      setAddingId(null)
    }
  }

  async function handleCreateAndAdd(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAddError(null)
    setCreating(true)
    try {
      const liste = await fetcher<ListeListItem>("/listes/", {
        method: "POST",
        body: { nom: newNom, objectif_id: newObjectifId ? Number(newObjectifId) : null },
      })
      await fetcher(`/listes/${liste.id}/items`, {
        method: "POST",
        body: { cible_type: cibleType, cible_id: cibleId },
      })
      onAdded(liste.nom)
    } catch (err) {
      setAddError(err instanceof ApiError ? err.message : "La création de la liste a échoué.")
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <div
        className="card flex max-h-[80vh] w-full max-w-2xl flex-col gap-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold">Ajouter à une liste</h2>
          <Button type="button" variant="secondary" onClick={onClose}>
            Fermer
          </Button>
        </div>

        <div className="flex items-center gap-2">
          <input
            type="text"
            className="input flex-1"
            placeholder="Rechercher une liste par nom…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            autoFocus
          />
          <Button type="button" variant="secondary" onClick={() => setShowCreateForm((v) => !v)}>
            Nouvelle liste…
          </Button>
        </div>

        {showCreateForm && (
          <form onSubmit={handleCreateAndAdd} className="card flex flex-wrap items-end gap-3 bg-gray-50">
            <div className="flex flex-col gap-1">
              <label htmlFor="new-liste-nom" className="label">Nom de la liste</label>
              <input
                id="new-liste-nom"
                type="text"
                className="input"
                required
                value={newNom}
                onChange={(e) => setNewNom(e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="new-liste-objectif" className="label">Objectif (optionnel)</label>
              <select
                id="new-liste-objectif"
                className="input"
                value={newObjectifId}
                onChange={(e) => setNewObjectifId(e.target.value)}
              >
                <option value="">—</option>
                {objectifs.map((o) => (
                  <option key={o.id} value={o.id}>{o.titre}</option>
                ))}
              </select>
            </div>
            <Button type="submit" disabled={creating}>
              {creating ? "Création…" : "Créer et ajouter"}
            </Button>
          </form>
        )}

        {loadError && <p className="alert-error">{loadError}</p>}
        {addError && <p className="alert-error">{addError}</p>}

        <div className="overflow-y-auto">
          <table className="table-base">
            <thead>
              <tr>
                <SortableHeader label="Nom" field="nom" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
                <SortableHeader
                  label="Objectif"
                  field="objectif_titre"
                  sortBy={sortBy}
                  sortOrder={sortOrder}
                  onSort={handleSort}
                />
                <SortableHeader
                  label="Éléments"
                  field="nb_elements"
                  sortBy={sortBy}
                  sortOrder={sortOrder}
                  onSort={handleSort}
                />
              </tr>
            </thead>
            <tbody>
              {data?.items.map((liste) => (
                <tr
                  key={liste.id}
                  className="cursor-pointer hover:bg-gray-50"
                  onClick={() => (addingId ? undefined : handlePick(liste))}
                >
                  <td>{liste.nom}</td>
                  <td>{liste.objectif_titre ?? "—"}</td>
                  <td>{addingId === liste.id ? "Ajout…" : liste.nb_elements}</td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={3} className="text-center text-gray-500">
                    Aucune liste ne correspond à cette recherche.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={setPage} />}
      </div>
    </div>
  )
}
