"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { useUrlUpdate } from "@/lib/useUrlListState"
import { type EnrichmentJob, type EnrichmentJobError, type Entreprise, type PaginatedResponse } from "@/lib/types"
import { TRANCHES_EFFECTIF } from "@/lib/tranche-effectif"
import { Button } from "@/components/ui/Button"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

type ColumnField = "nom" | "siren_siret" | "ville" | "tranche_effectif" | "activite" | "code_naf" | "created_at"

const COLUMNS: ReadonlyArray<{ field: ColumnField; label: string; defaultWidth: number }> = [
  { field: "nom", label: "Nom", defaultWidth: 200 },
  { field: "siren_siret", label: "SIREN/SIRET", defaultWidth: 140 },
  { field: "ville", label: "Ville", defaultWidth: 120 },
  { field: "tranche_effectif", label: "Taille", defaultWidth: 160 },
  { field: "activite", label: "Activité", defaultWidth: 160 },
  { field: "code_naf", label: "Code NAF", defaultWidth: 100 },
  { field: "created_at", label: "Créé le", defaultWidth: 110 },
]

type TextFilters = Omit<Record<ColumnField, string>, "nom">

// Sentinel de sélection pour "tranche d'effectif non renseignée" (FR-039) — distinct de ""
// qui signifie "aucun filtre". Alimenté par le tableau de bord entreprises (drill-down).
const VIDE_SENTINEL = "__vide__"

const JOB_DONE_STATUSES = new Set(["done", "failed"])

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export default function EntreprisesPage() {
  const { fetcher } = useAuth()
  const searchParams = useSearchParams()
  const update = useUrlUpdate()
  const [data, setData] = useState<PaginatedResponse<Entreprise> | null>(null)

  // Source de vérité = URL (voir useUrlListState) : un retour navigateur depuis une
  // fiche entreprise retrouve donc la liste dans son dernier état trié/filtré (FR-075).
  const search = searchParams.get("q") ?? ""
  const trancheEffectifVideParam = searchParams.get("tranche_effectif_vide") === "true"
  const sirenSiret = searchParams.get("siren_siret") ?? ""
  const ville = searchParams.get("ville") ?? ""
  const trancheEffectif = trancheEffectifVideParam ? VIDE_SENTINEL : searchParams.get("tranche_effectif") ?? ""
  const activiteText = searchParams.get("activite") ?? ""
  const activiteVide = searchParams.get("activite_vide") === "true"
  const codeNaf = searchParams.get("code_naf") ?? ""
  const createdAt = searchParams.get("created_at") ?? ""
  const pageParam = Number(searchParams.get("page"))
  const page = Number.isInteger(pageParam) && pageParam > 0 ? pageParam : 1
  const sortBy = searchParams.get("sort_by") ?? "nom"
  const sortOrder = searchParams.get("sort_order") === "desc" ? "desc" : "asc"

  const filters: TextFilters = {
    siren_siret: sirenSiret,
    ville,
    tranche_effectif: trancheEffectif,
    activite: activiteText,
    code_naf: codeNaf,
    created_at: createdAt,
  }

  const [columnWidths, setColumnWidths] = useState<Record<ColumnField, number>>(
    Object.fromEntries(COLUMNS.map((c) => [c.field, c.defaultWidth])) as Record<ColumnField, number>
  )
  const [exporting, setExporting] = useState(false)
  const [exportingDirigeants, setExportingDirigeants] = useState<"complete" | "minimal" | null>(null)
  const [enriching, setEnriching] = useState(false)
  const [enrichmentJob, setEnrichmentJob] = useState<EnrichmentJob | null>(null)
  const [enrichmentErrors, setEnrichmentErrors] = useState<EnrichmentJobError[]>([])
  // Détecté juste après le POST : si le job est déjà "done"/"failed" à ce moment-là, le
  // traitement s'est fait de façon synchrone (FR-046) ; sinon il tourne en tâche de fond.
  const [ranInBackground, setRanInBackground] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [exportError, setExportError] = useState<string | null>(null)
  const [enrichError, setEnrichError] = useState<string | null>(null)

  function describeError(err: unknown, fallback: string): string {
    return err instanceof ApiError ? err.message : fallback
  }

  // Recherche/filtres/tri partagés entre la liste paginée et l'export CSV (FR-042) :
  // l'export doit toujours porter exactement sur ce que l'écran affiche/filtre.
  // Fonction volontairement non mémoïsée (pas de useCallback) : ses dépendances sont
  // dérivées de l'URL à chaque rendu, et la règle ESLint react-hooks/preserve-manual-
  // memoization ne peut pas prouver leur stabilité — voir l'effet ci-dessous qui
  // liste explicitement les champs primitifs à la place.
  function buildFilterParams(): URLSearchParams {
    const params = new URLSearchParams({ sort_by: sortBy, sort_order: sortOrder })
    if (search) params.set("q", search)
    const currentFilters: TextFilters = {
      siren_siret: sirenSiret,
      ville,
      tranche_effectif: trancheEffectif,
      activite: activiteText,
      code_naf: codeNaf,
      created_at: createdAt,
    }
    for (const [field, value] of Object.entries(currentFilters)) {
      if (field === "tranche_effectif" && value === VIDE_SENTINEL) {
        params.set("tranche_effectif_vide", "true")
        continue
      }
      if (field === "activite" && activiteVide) continue
      if (value) params.set(field, value)
    }
    if (activiteVide) params.set("activite_vide", "true")
    return params
  }

  function load() {
    const params = buildFilterParams()
    params.set("page", String(page))
    params.set("size", "20")
    fetcher<PaginatedResponse<Entreprise>>(`/entreprises/?${params.toString()}`)
      .then((result) => {
        setData(result)
        setLoadError(null)
      })
      .catch((err) => setLoadError(describeError(err, "Impossible de charger les entreprises.")))
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetcher, page, sortBy, sortOrder, search, sirenSiret, ville, trancheEffectif, activiteText, activiteVide, codeNaf, createdAt])

  function downloadBlob(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = filename
    link.click()
    URL.revokeObjectURL(url)
  }

  async function handleExport() {
    setExporting(true)
    setExportError(null)
    try {
      const blob = await fetcher<Blob>(`/entreprises/export?${buildFilterParams().toString()}`, {
        responseType: "blob",
      })
      downloadBlob(blob, "entreprises.csv")
    } catch (err) {
      setExportError(describeError(err, "L'export a échoué."))
    } finally {
      setExporting(false)
    }
  }

  async function handleExportDirigeants(complete: boolean) {
    setExportingDirigeants(complete ? "complete" : "minimal")
    setExportError(null)
    try {
      const params = buildFilterParams()
      params.set("complete", String(complete))
      const blob = await fetcher<Blob>(`/entreprises/export-dirigeants?${params.toString()}`, {
        responseType: "blob",
      })
      downloadBlob(blob, complete ? "dirigeants.csv" : "dirigeants-minimal.csv")
    } catch (err) {
      setExportError(describeError(err, "L'export des dirigeants a échoué."))
    } finally {
      setExportingDirigeants(null)
    }
  }

  async function handleBulkEnrich() {
    setEnriching(true)
    setEnrichmentErrors([])
    setEnrichError(null)
    try {
      let job = await fetcher<EnrichmentJob>("/imports/dirigeants", { method: "POST" })
      setEnrichmentJob(job)
      setRanInBackground(!JOB_DONE_STATUSES.has(job.status))
      while (!JOB_DONE_STATUSES.has(job.status)) {
        await wait(1500)
        job = await fetcher<EnrichmentJob>(`/imports/dirigeants/${job.id}`)
        setEnrichmentJob(job)
      }
      if (job.error_count > 0) {
        setEnrichmentErrors(await fetcher<EnrichmentJobError[]>(`/imports/dirigeants/${job.id}/errors`))
      }
      load()
    } catch (err) {
      setEnrichError(describeError(err, "L'enrichissement en masse a échoué."))
    } finally {
      setEnriching(false)
    }
  }

  function handleSort(field: string, order: "asc" | "desc") {
    update({ sort_by: field, sort_order: order, page: null })
  }

  function handleResize(field: string, width: number) {
    setColumnWidths((prev) => ({ ...prev, [field]: width }))
  }

  function handleFilterChange(field: ColumnField, value: string) {
    if (field === "nom") {
      update({ q: value || null, page: null })
      return
    }
    if (field === "tranche_effectif") {
      if (value === VIDE_SENTINEL) update({ tranche_effectif_vide: "true", tranche_effectif: null, page: null })
      else update({ tranche_effectif: value || null, tranche_effectif_vide: null, page: null })
      return
    }
    const patch: Record<string, string | null> = { [field]: value || null, page: null }
    if (field === "activite" && activiteVide) patch.activite_vide = null
    update(patch)
  }

  function filterValue(field: ColumnField): string {
    return field === "nom" ? search : filters[field]
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Entreprises</h1>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={handleExport} disabled={exporting}>
            {exporting ? "Export…" : "Exporter en CSV"}
          </Button>
          <Button
            variant="secondary"
            onClick={() => handleExportDirigeants(true)}
            disabled={exportingDirigeants !== null}
          >
            {exportingDirigeants === "complete" ? "Export…" : "Exporter les dirigeants (complet)"}
          </Button>
          <Button
            variant="secondary"
            onClick={() => handleExportDirigeants(false)}
            disabled={exportingDirigeants !== null}
          >
            {exportingDirigeants === "minimal" ? "Export…" : "Exporter les dirigeants (nom/entreprise)"}
          </Button>
          <Button variant="secondary" onClick={handleBulkEnrich} disabled={enriching}>
            {enriching ? "Enrichissement…" : "Enrichir les dirigeants manquants"}
          </Button>
          <Link href="/entreprises/import">
            <Button variant="secondary">Importer des entreprises</Button>
          </Link>
          <Link href="/entreprises/nouveau">
            <Button>Nouvelle entreprise</Button>
          </Link>
        </div>
      </div>

      {loadError && <p className="alert-error">{loadError}</p>}
      {exportError && <p className="alert-error">{exportError}</p>}
      {enrichError && <p className="alert-error">{enrichError}</p>}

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
                  width={columnWidths[c.field]}
                  onResize={handleResize}
                />
              ))}
            </tr>
            <tr>
              {COLUMNS.map((c) =>
                c.field === "tranche_effectif" ? (
                  <th key={c.field} className="cursor-default" style={{ width: columnWidths[c.field] }}>
                    <select
                      className="input py-1 text-xs"
                      aria-label="Filtrer par taille"
                      value={filterValue(c.field)}
                      onChange={(e) => handleFilterChange(c.field, e.target.value)}
                    >
                      <option value="">Toutes</option>
                      <option value={VIDE_SENTINEL}>Non renseigné</option>
                      {TRANCHES_EFFECTIF.map((t) => (
                        <option key={t} value={t}>
                          {t}
                        </option>
                      ))}
                    </select>
                  </th>
                ) : c.field === "activite" ? (
                  <th key={c.field} className="cursor-default" style={{ width: columnWidths[c.field] }}>
                    <div className="flex flex-col gap-0.5">
                      <input
                        type="text"
                        className="input py-1 text-xs"
                        aria-label={`Filtrer par ${c.label}`}
                        value={filterValue(c.field)}
                        disabled={activiteVide}
                        onChange={(e) => handleFilterChange(c.field, e.target.value)}
                      />
                      <label className="flex items-center gap-1 text-[10px] font-normal text-gray-500">
                        <input
                          type="checkbox"
                          checked={activiteVide}
                          onChange={(e) => {
                            const checked = e.target.checked
                            const patch: Record<string, string | null> = {
                              activite_vide: checked ? "true" : null,
                              page: null,
                            }
                            if (checked) patch.activite = null
                            update(patch)
                          }}
                        />
                        Non renseigné
                      </label>
                    </div>
                  </th>
                ) : (
                  <th key={c.field} className="cursor-default" style={{ width: columnWidths[c.field] }}>
                    <input
                      type="text"
                      className="input py-1 text-xs"
                      aria-label={`Filtrer par ${c.label}`}
                      value={filterValue(c.field)}
                      onChange={(e) => handleFilterChange(c.field, e.target.value)}
                    />
                  </th>
                )
              )}
            </tr>
          </thead>
          <tbody>
            {data?.items.map((entreprise) => (
              <tr key={entreprise.id} className="hover:bg-gray-50">
                <td style={{ width: columnWidths.nom, maxWidth: columnWidths.nom }}>
                  <Link
                    href={`/entreprises/${entreprise.id}`}
                    className="block truncate font-medium text-indigo-600 hover:underline"
                    title={entreprise.nom}
                  >
                    {entreprise.nom}
                  </Link>
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.siren_siret, maxWidth: columnWidths.siren_siret }}
                  title={entreprise.siren_siret}
                >
                  {entreprise.siren_siret}
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.ville, maxWidth: columnWidths.ville }}
                  title={entreprise.ville ?? undefined}
                >
                  {entreprise.ville ?? "—"}
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.tranche_effectif, maxWidth: columnWidths.tranche_effectif }}
                  title={entreprise.tranche_effectif ?? undefined}
                >
                  {entreprise.tranche_effectif ?? "—"}
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.activite, maxWidth: columnWidths.activite }}
                  title={entreprise.activite ?? undefined}
                >
                  {entreprise.activite ?? "—"}
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.code_naf, maxWidth: columnWidths.code_naf }}
                  title={entreprise.code_naf ?? undefined}
                >
                  {entreprise.code_naf ?? "—"}
                </td>
                <td
                  className="truncate"
                  style={{ width: columnWidths.created_at, maxWidth: columnWidths.created_at }}
                >
                  {entreprise.created_at?.slice(0, 10) ?? "—"}
                </td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr>
                <td colSpan={COLUMNS.length} className="text-center text-gray-500">
                  Aucune entreprise. Créez-en une ou importez un fichier.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {data && (
        <Pagination page={data.page} pages={data.pages} total={data.total} onPage={(p) => update({ page: String(p) })} />
      )}

      {enrichmentJob && (
        <section className="card flex flex-col gap-3">
          <h2 className="text-lg font-semibold">Enrichissement des dirigeants</h2>
          {JOB_DONE_STATUSES.has(enrichmentJob.status) ? (
            <>
              <p className="text-sm">
                {enrichmentJob.success_count} entreprise(s) enrichie(s) / {enrichmentJob.error_count}{" "}
                en échec, sur {enrichmentJob.total_entreprises} entreprise(s) sans dirigeant.
              </p>
              {enrichmentErrors.length > 0 ? (
                <table className="table-base">
                  <thead>
                    <tr>
                      <th>Entreprise</th>
                      <th>Raison</th>
                    </tr>
                  </thead>
                  <tbody>
                    {enrichmentErrors.map((e) => (
                      <tr key={e.id}>
                        <td>{e.entreprise_nom}</td>
                        <td>{e.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="text-sm text-gray-500">Aucun échec.</p>
              )}
            </>
          ) : (
            <p className="text-sm text-gray-500">
              Traitement en cours sur {enrichmentJob.total_entreprises} entreprise(s) sans dirigeant…{" "}
              {ranInBackground
                ? "Il tourne en tâche de fond : vous pouvez continuer à utiliser l'application, cette section se mettra à jour automatiquement tant que vous restez sur cette page."
                : "Merci de patienter."}
            </p>
          )}
        </section>
      )}
    </div>
  )
}
