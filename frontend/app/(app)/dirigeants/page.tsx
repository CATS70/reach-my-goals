"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import { useAuth } from "@/lib/auth-context"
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
  const [data, setData] = useState<PaginatedResponse<DirigeantListItem> | null>(null)
  const [filters, setFilters] = useState<Record<ColumnField, string>>({
    nom: "",
    fonction: "",
    entreprise: "",
    telephone: "",
    email: "",
  })
  const [page, setPage] = useState(1)
  const [sortBy, setSortBy] = useState("nom")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc")

  const load = useCallback(() => {
    const params = new URLSearchParams({
      sort_by: sortBy,
      sort_order: sortOrder,
      page: String(page),
      size: "20",
    })
    for (const [field, value] of Object.entries(filters)) {
      if (value) params.set(field, value)
    }
    fetcher<PaginatedResponse<DirigeantListItem>>(`/dirigeants/?${params.toString()}`)
      .then(setData)
      .catch(() => undefined)
  }, [fetcher, page, sortBy, sortOrder, filters])

  useEffect(() => {
    load()
  }, [load])

  function handleSort(field: string, order: "asc" | "desc") {
    setSortBy(field)
    setSortOrder(order)
    setPage(1)
  }

  function handleFilterChange(field: ColumnField, value: string) {
    setPage(1)
    setFilters((prev) => ({ ...prev, [field]: value }))
  }

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Dirigeants</h1>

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

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={setPage} />}
    </div>
  )
}
