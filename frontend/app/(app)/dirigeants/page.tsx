"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { useUrlUpdate } from "@/lib/useUrlListState"
import { type DirigeantListItem, type PaginatedResponse } from "@/lib/types"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

type ColumnField = "nom" | "fonction" | "entreprise" | "telephone" | "email"

const COLUMNS: ReadonlyArray<{ field: ColumnField; label: string }> = [
  { field: "nom", label: "Nom" },
  { field: "fonction", label: "Fonction" },
  { field: "entreprise", label: "Entreprise" },
  { field: "telephone", label: "Téléphone" },
  { field: "email", label: "Email" },
]

export default function DirigeantsPage() {
  const { fetcher } = useAuth()
  const searchParams = useSearchParams()
  const update = useUrlUpdate()
  const [data, setData] = useState<PaginatedResponse<DirigeantListItem> | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)

  // Source de vérité = URL (voir useUrlListState) : un retour navigateur depuis une
  // fiche dirigeant/entreprise retrouve la liste dans son dernier état trié/filtré.
  const nomFilter = searchParams.get("nom") ?? ""
  const fonctionFilter = searchParams.get("fonction") ?? ""
  const entrepriseFilter = searchParams.get("entreprise") ?? ""
  const telephoneFilter = searchParams.get("telephone") ?? ""
  const emailFilter = searchParams.get("email") ?? ""
  const pageParam = Number(searchParams.get("page"))
  const page = Number.isInteger(pageParam) && pageParam > 0 ? pageParam : 1
  const sortBy = searchParams.get("sort_by") ?? "nom"
  const sortOrder = searchParams.get("sort_order") === "desc" ? "desc" : "asc"

  const filters: Record<ColumnField, string> = {
    nom: nomFilter,
    fonction: fonctionFilter,
    entreprise: entrepriseFilter,
    telephone: telephoneFilter,
    email: emailFilter,
  }

  // Fonction volontairement non mémoïsée : ses dépendances sont dérivées de l'URL à
  // chaque rendu, incompatibles avec la mémoïsation manuelle (voir entreprises/page.tsx).
  function load() {
    const params = new URLSearchParams({
      sort_by: sortBy,
      sort_order: sortOrder,
      page: String(page),
      size: "20",
    })
    const currentFilters: Record<ColumnField, string> = {
      nom: nomFilter,
      fonction: fonctionFilter,
      entreprise: entrepriseFilter,
      telephone: telephoneFilter,
      email: emailFilter,
    }
    for (const [field, value] of Object.entries(currentFilters)) {
      if (value) params.set(field, value)
    }
    fetcher<PaginatedResponse<DirigeantListItem>>(`/dirigeants/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(err instanceof ApiError ? err.message : "Impossible de charger les dirigeants."))
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher, page, sortBy, sortOrder, nomFilter, fonctionFilter, entrepriseFilter, telephoneFilter, emailFilter])

  function handleSort(field: string, order: "asc" | "desc") {
    update({ sort_by: field, sort_order: order, page: null })
  }

  function handleFilterChange(field: ColumnField, value: string) {
    update({ [field]: value || null, page: null })
  }

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Dirigeants</h1>

      {loadError && <p className="alert-error">{loadError}</p>}

      <div className="card overflow-x-auto">
        <table className="table-base table-fixed">
          <thead>
            <tr>
              {COLUMNS.map((c) => (
                <SortableHeader
                  key={c.field}
                  label={c.label}
                  field={c.field}
                  sortBy={sortBy}
                  sortOrder={sortOrder}
                  onSort={handleSort}
                />
              ))}
            </tr>
            <tr>
              {COLUMNS.map((c) => (
                <th key={c.field} className="cursor-default">
                  <input
                    type="text"
                    className="input py-1 text-xs"
                    aria-label={`Filtrer par ${c.label}`}
                    value={filters[c.field]}
                    onChange={(e) => handleFilterChange(c.field, e.target.value)}
                  />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data?.items.map((dirigeant) => (
              <tr key={dirigeant.id} className="hover:bg-gray-50">
                <td>
                  <Link
                    href={`/dirigeants/${dirigeant.id}`}
                    className="block truncate font-medium text-indigo-600 hover:underline"
                  >
                    {dirigeant.nom}
                  </Link>
                </td>
                <td className="truncate">{dirigeant.fonction ?? "—"}</td>
                <td className="truncate">
                  <Link
                    href={`/entreprises/${dirigeant.entreprise_id}`}
                    className="text-indigo-600 hover:underline"
                  >
                    {dirigeant.entreprise_nom}
                  </Link>
                </td>
                <td className="truncate">{dirigeant.telephone ?? "—"}</td>
                <td className="truncate">{dirigeant.email ?? "—"}</td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr>
                <td colSpan={COLUMNS.length} className="text-center text-gray-500">
                  Aucun dirigeant.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={(p) => update({ page: String(p) })} />}
    </div>
  )
}
