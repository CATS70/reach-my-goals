import { Statut } from "@/lib/types"

const LABELS: Record<Statut, string> = {
  [Statut.A_FAIRE]: "À faire",
  [Statut.EN_COURS]: "En cours",
  [Statut.TERMINE]: "Terminé",
  [Statut.ANNULE]: "Annulé",
}

const STYLES: Record<Statut, string> = {
  [Statut.A_FAIRE]: "bg-gray-100 text-gray-700",
  [Statut.EN_COURS]: "bg-blue-100 text-blue-700",
  [Statut.TERMINE]: "bg-green-100 text-green-700",
  [Statut.ANNULE]: "bg-red-100 text-red-700",
}

export function StatusBadge({ statut }: Readonly<{ statut: Statut }>) {
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${STYLES[statut]}`}>
      {LABELS[statut]}
    </span>
  )
}
