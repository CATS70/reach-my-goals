import type { NextConfig } from "next"

// package.json force "next dev --webpack" : Turbopack (défaut de `next dev` sur
// cette version de Next.js) plante de façon reproductible sur la page la plus
// lourde de l'app (entreprises/[id]) — panic interne pendant la recompilation
// HMR ("Failed to write app endpoint ... Next.js package not found"),
// provoquant en pratique un rechargement en boucle côté navigateur. `next build`
// (production) n'est pas concerné — le panic est spécifique au chemin de
// recompilation incrémentale du mode dev. À revoir lors d'une prochaine montée
// de version de Next.js.
const nextConfig: NextConfig = {
  output: "standalone",
}

export default nextConfig
