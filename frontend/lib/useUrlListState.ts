"use client"

import { usePathname, useRouter, useSearchParams } from "next/navigation"

export type UrlPatch = Record<string, string | null>

// Écrit page/tri/filtres d'une liste dans l'URL via un remplacement d'historique (pas
// de push) : un retour navigateur depuis une fiche retrouve la liste dans son dernier
// état trié/filtré, sans empiler une entrée d'historique par changement de filtre.
// `null` (ou "") retire le paramètre au lieu de l'écrire vide.
//
// Ne retourne pas `searchParams` : la page doit l'obtenir elle-même via
// `useSearchParams()` (next/navigation) et non via ce hook — le passer à travers un
// hook applicatif fait perdre au compilateur React la preuve de stabilité qu'il
// accorde nativement au hook Next.js, et casse la mémoïsation manuelle (useCallback)
// des pages qui en dépendent (règle ESLint react-hooks/preserve-manual-memoization).
export function useUrlUpdate() {
  const router = useRouter()
  const pathname = usePathname()
  const searchParams = useSearchParams()

  return function update(patch: UrlPatch) {
    const params = new URLSearchParams(searchParams.toString())
    for (const [key, value] of Object.entries(patch)) {
      if (value === null || value === "") params.delete(key)
      else params.set(key, value)
    }
    const query = params.toString()
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false })
  }
}
