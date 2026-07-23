"use client"

import { useEffect, useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import type { ImportJob, ImportRowError, ModeleImport } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"

const TARGET_FIELDS = [
  "nom",
  "siren_siret",
  "adresse",
  "code_postal",
  "ville",
  "tranche_effectif",
  "code_naf",
  "activite",
  "telephone",
  "site_web",
] as const

export default function ImportEntreprisesPage() {
  const { fetcher } = useAuth()
  const [file, setFile] = useState<File | null>(null)
  const [delimiter, setDelimiter] = useState(";")
  const [columns, setColumns] = useState<string[]>([])
  const [mapping, setMapping] = useState<Record<string, string>>({})
  const [modeles, setModeles] = useState<ModeleImport[]>([])
  const [selectedModeleId, setSelectedModeleId] = useState("")
  const [saveAsModele, setSaveAsModele] = useState(false)
  const [modeleNom, setModeleNom] = useState("")
  const [job, setJob] = useState<ImportJob | null>(null)
  const [errors, setErrors] = useState<ImportRowError[]>([])
  const [submitting, setSubmitting] = useState(false)
  const [fileError, setFileError] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [modelesError, setModelesError] = useState<string | null>(null)

  useEffect(() => {
    fetcher<ModeleImport[]>("/imports/modeles")
      .then((result) => {
        setModeles(result)
        setModelesError(null)
      })
      .catch((err) =>
        setModelesError(
          err instanceof ApiError ? err.message : "Impossible de charger les modèles de mapping existants."
        )
      )
  }, [fetcher])

  async function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0] ?? null
    event.target.value = ""
    setFile(selected)
    setFileError(null)
    setJob(null)
    if (!selected) return
    const text = await selected.text()
    const headerLine = text.split(/\r?\n/, 1)[0] ?? ""
    if (!headerLine) {
      setFileError("Le fichier semble vide ou illisible.")
      return
    }
    const detected = headerLine.split(delimiter).map((c) => c.trim())

    const seen = new Set<string>()
    const duplicates = new Set<string>()
    for (const col of detected) {
      if (seen.has(col)) duplicates.add(col)
      else seen.add(col)
    }
    if (duplicates.size > 0) {
      setFileError(
        `Le fichier contient des colonnes en double : ${[...duplicates].join(", ")}. Corrigez l'en-tête CSV avant d'importer.`,
      )
      return
    }

    setColumns(detected)
    setMapping(Object.fromEntries(detected.map((c) => [c, ""])))
  }

  function applyModele(modeleId: string) {
    setSelectedModeleId(modeleId)
    const modele = modeles.find((m) => String(m.id) === modeleId)
    if (modele) {
      setDelimiter(modele.delimiteur)
      setMapping(modele.mapping_colonnes)
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) return
    setSubmitting(true)
    setSubmitError(null)
    setJob(null)
    try {
      const finalMapping = Object.fromEntries(
        Object.entries(mapping).filter(([, target]) => target !== ""),
      )

      if (saveAsModele && modeleNom) {
        await fetcher("/imports/modeles", {
          method: "POST",
          body: { nom: modeleNom, mapping_colonnes: finalMapping, delimiteur: delimiter },
        })
      }

      const formData = new FormData()
      formData.append("file", file)
      formData.append("mapping", JSON.stringify(finalMapping))
      formData.append("delimiter", delimiter)

      const result = await fetcher<ImportJob>("/imports/entreprises", {
        method: "POST",
        body: formData,
      })
      setJob(result)
      setErrors(await fetcher<ImportRowError[]>(`/imports/entreprises/${result.id}/errors`))
    } catch (err) {
      setSubmitError(
        err instanceof ApiError ? err.message : "L'import a échoué (problème réseau ou serveur).",
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold">Importer des entreprises</h1>

      <form onSubmit={handleSubmit} className="card flex flex-col gap-4">
        <div className="flex items-end gap-3">
          <div className="flex flex-col gap-1">
            <label htmlFor="file" className="label">
              Fichier CSV
            </label>
            <input id="file" type="file" accept=".csv,text/csv" onChange={handleFileChange} />
          </div>
          <TextField
            id="delimiter"
            label="Délimiteur"
            value={delimiter}
            onChange={(e) => setDelimiter(e.target.value)}
            maxLength={1}
            className="w-20"
          />
        </div>
        {fileError && <p className="alert-error">{fileError}</p>}
        {modelesError && <p className="alert-error">{modelesError}</p>}

        {columns.length > 0 && (
          <div className="flex flex-col gap-3">
            {modeles.length > 0 && (
              <SelectField
                id="modele"
                label="Modèle de mapping existant"
                value={selectedModeleId}
                onChange={(e) => applyModele(e.target.value)}
              >
                <option value="">Mapping manuel</option>
                {modeles.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.nom}
                  </option>
                ))}
              </SelectField>
            )}

            <table className="table-base">
              <thead>
                <tr>
                  <th>Colonne du fichier</th>
                  <th>Champ entreprise</th>
                </tr>
              </thead>
              <tbody>
                {columns.map((col) => (
                  <tr key={col}>
                    <td>{col}</td>
                    <td>
                      <select
                        value={mapping[col] ?? ""}
                        onChange={(e) => setMapping({ ...mapping, [col]: e.target.value })}
                        className="input"
                      >
                        <option value="">Ignorer</option>
                        {TARGET_FIELDS.map((f) => (
                          <option key={f} value={f}>
                            {f}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <label htmlFor="save-modele" className="flex items-center gap-2 text-sm">
              <input
                id="save-modele"
                type="checkbox"
                checked={saveAsModele}
                onChange={(e) => setSaveAsModele(e.target.checked)}
              />
              Enregistrer ce mapping comme modèle réutilisable
            </label>
            {saveAsModele && (
              <TextField
                id="modele-nom"
                label="Nom du modèle"
                required
                value={modeleNom}
                onChange={(e) => setModeleNom(e.target.value)}
              />
            )}

            <div>
              <Button type="submit" disabled={submitting}>
                Lancer l’import
              </Button>
            </div>
          </div>
        )}
      </form>

      {submitError && <p className="alert-error">{submitError}</p>}

      {job && (
        <section className="card flex flex-col gap-3">
          <h2 className="text-lg font-semibold">Rapport d’import</h2>
          {job.success_count === 0 && job.total_rows > 0 ? (
            <p className="alert-error">
              Échec complet : 0 ligne importée sur {job.total_rows} — voir le détail ci-dessous.
            </p>
          ) : job.error_count > 0 ? (
            <p className="alert-error">
              {job.success_count} importée(s) / {job.error_count} rejetée(s) sur {job.total_rows}{" "}
              ligne(s) — voir le détail ci-dessous.
            </p>
          ) : (
            <p className="text-sm">
              {job.success_count} importée(s) / {job.error_count} rejetée(s) sur {job.total_rows} ligne(s).
            </p>
          )}
          {errors.length > 0 ? (
            <table className="table-base">
              <thead>
                <tr>
                  <th>Ligne</th>
                  <th>Raison</th>
                </tr>
              </thead>
              <tbody>
                {errors.map((e) => (
                  <tr key={e.id}>
                    <td>{e.row_number}</td>
                    <td>{e.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="text-sm text-gray-500">Aucune ligne rejetée.</p>
          )}
        </section>
      )}
    </div>
  )
}
