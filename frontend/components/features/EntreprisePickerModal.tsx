"use client"

import { useEffect, useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { type Entreprise, type PaginatedResponse } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

type Props = Readonly<{
  onClose: () => void
  onSelect: (entreprise: Entreprise) => void
}>

const PAGE_SIZE = 10

// Le parent démonte ce composant à la fermeture (rendu conditionnel), donc l'état
// ci-dessous repart naturellement à neuf à chaque ouverture — pas besoin d'un
// effet de réinitialisation.
export function EntreprisePickerModal({ onClose, onSelect }: Props) {
  const { fetcher } = useAuth()
  const [data, setData] = useState<PaginatedResponse<Entreprise> | null>(null)
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(1)
  const [sortBy, setSortBy] = useState("nom")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc")
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    const params = new URLSearchParams({
      page: String(page),
      size: String(PAGE_SIZE),
      sort_by: sortBy,
      sort_order: sortOrder,
    })
    if (search) params.set("q", search)
    fetcher<PaginatedResponse<Entreprise>>(`/entreprises/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(err instanceof ApiError ? err.message : "Impossible de charger les entreprises."))
  }, [fetcher, page, sortBy, sortOrder, search])

  function handleSort(field: string, order: "asc" | "desc") {
    setSortBy(field)
    setSortOrder(order)
    setPage(1)
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={onClose}
    >
      <div
        className="card flex max-h-[80vh] w-full max-w-2xl flex-col gap-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold">Choisir une entreprise</h2>
          <Button type="button" variant="secondary" onClick={onClose}>
            Fermer
          </Button>
        </div>

        <input
          type="text"
          className="input"
          placeholder="Rechercher par nom…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          autoFocus
        />

        {loadError && <p className="alert-error">{loadError}</p>}

        <div className="overflow-y-auto">
          <table className="table-base">
            <thead>
              <tr>
                <SortableHeader label="Nom" field="nom" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
                <SortableHeader label="Ville" field="ville" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
                <SortableHeader
                  label="SIREN/SIRET"
                  field="siren_siret"
                  sortBy={sortBy}
                  sortOrder={sortOrder}
                  onSort={handleSort}
                />
              </tr>
            </thead>
            <tbody>
              {data?.items.map((entreprise) => (
                <tr
                  key={entreprise.id}
                  className="cursor-pointer hover:bg-gray-50"
                  onClick={() => onSelect(entreprise)}
                >
                  <td>{entreprise.nom}</td>
                  <td>{entreprise.ville ?? "—"}</td>
                  <td>{entreprise.siren_siret}</td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={3} className="text-center text-gray-500">
                    Aucune entreprise ne correspond à cette recherche.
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
