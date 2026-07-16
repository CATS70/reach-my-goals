import Link from "next/link"
import type { EntrepriseTrancheGroup } from "@/lib/types"

const NON_RENSEIGNE = "Non renseigné"

function buildHref(trancheEffectif: string | null, activite?: string | null): string {
  const params = new URLSearchParams()
  if (trancheEffectif === null) {
    params.set("tranche_effectif_vide", "true")
  } else {
    params.set("tranche_effectif", trancheEffectif)
  }
  if (activite !== undefined) {
    if (activite === null) {
      params.set("activite_vide", "true")
    } else {
      params.set("activite", activite)
    }
  }
  return `/entreprises?${params.toString()}`
}

export function EntrepriseBreakdownWidget({
  groups,
}: Readonly<{ groups: EntrepriseTrancheGroup[] }>) {
  return (
    <div className="card">
      <h3 className="mb-3 text-sm font-semibold text-gray-700">
        Entreprises par tranche d&rsquo;effectif et activité
      </h3>
      {groups.length === 0 ? (
        <p className="text-sm text-gray-500">Aucune entreprise.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {groups.map((group) => (
            <li key={group.tranche_effectif ?? "__vide__"}>
              {/* Replié par défaut : évite une liste indigeste avec beaucoup de tranches (FR-041). */}
              <details className="group">
                <summary className="flex cursor-pointer list-none items-center justify-between text-sm font-medium text-gray-800 [&::-webkit-details-marker]:hidden">
                  <span className="flex items-center gap-1.5">
                    <span className="text-xs text-gray-400 transition-transform group-open:rotate-90">
                      ▶
                    </span>
                    {group.tranche_effectif ?? NON_RENSEIGNE}
                  </span>
                  <Link
                    href={buildHref(group.tranche_effectif)}
                    onClick={(e) => e.stopPropagation()}
                    className="rounded-full bg-indigo-100 px-2 py-0.5 text-indigo-700 hover:bg-indigo-200"
                  >
                    {group.count}
                  </Link>
                </summary>
                <ul className="mt-1 flex flex-col gap-1 pl-5">
                  {group.activites.map((a) => (
                    <li
                      key={a.activite ?? "__vide__"}
                      className="flex items-center justify-between text-sm text-gray-600"
                    >
                      <span>{a.activite ?? NON_RENSEIGNE}</span>
                      <Link
                        href={buildHref(group.tranche_effectif, a.activite)}
                        className="rounded-full bg-gray-100 px-2 py-0.5 font-medium text-gray-700 hover:bg-gray-200"
                      >
                        {a.count}
                      </Link>
                    </li>
                  ))}
                </ul>
              </details>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
