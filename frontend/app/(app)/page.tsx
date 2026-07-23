"use client"

import { useEffect, useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { UserRole, type Dashboard } from "@/lib/types"
import { DashboardWidget } from "@/components/features/DashboardWidget"
import { EntrepriseBreakdownWidget } from "@/components/features/EntrepriseBreakdownWidget"

export default function DashboardPage() {
  const { user, fetcher } = useAuth()
  const [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [allUsers, setAllUsers] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    fetcher<Dashboard>(`/dashboard/?all_users=${allUsers}`)
      .then((result) => {
        setDashboard(result)
        setLoadError(null)
      })
      .catch((err) =>
        setLoadError(err instanceof ApiError ? err.message : "Impossible de charger le tableau de bord.")
      )
  }, [fetcher, allUsers])

  if (loadError) return <p className="alert-error">{loadError}</p>

  if (!dashboard) return <p className="text-sm text-gray-500">Chargement…</p>

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Tableau de bord</h1>
        {user?.role === UserRole.ADMIN && (
          <label htmlFor="all-users" className="flex items-center gap-2 text-sm text-gray-600">
            <input
              id="all-users"
              type="checkbox"
              checked={allUsers}
              onChange={(e) => setAllUsers(e.target.checked)}
            />
            Tous les utilisateurs
          </label>
        )}
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <DashboardWidget
          title="Tâches par statut"
          rows={dashboard.taches_par_statut.map((r) => ({ label: r.statut, count: r.count }))}
        />
        <DashboardWidget
          title="Tâches par priorité"
          rows={dashboard.taches_par_priorite.map((r) => ({ label: r.priorite, count: r.count }))}
        />
        <DashboardWidget
          title="Objectifs par statut"
          rows={dashboard.objectifs_par_statut.map((r) => ({ label: r.statut, count: r.count }))}
        />
        <DashboardWidget
          title="Objectifs par priorité"
          rows={dashboard.objectifs_par_priorite.map((r) => ({ label: r.priorite, count: r.count }))}
        />
      </div>

      <EntrepriseBreakdownWidget groups={dashboard.entreprises_par_tranche_et_activite} />
    </div>
  )
}
