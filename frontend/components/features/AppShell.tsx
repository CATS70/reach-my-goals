"use client"

import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { useEffect } from "react"
import { useAuth } from "@/lib/auth-context"
import { UserRole } from "@/lib/types"
import { openGoogleCalendarHome } from "@/lib/googleCalendar"
import { NotificationBell } from "@/components/features/NotificationBell"

const NAV_LINKS = [
  { href: "/", label: "Tableau de bord" },
  { href: "/entreprises", label: "Entreprises" },
  { href: "/dirigeants", label: "Dirigeants" },
  { href: "/taches", label: "Tâches" },
  { href: "/objectifs", label: "Objectifs" },
  { href: "/listes", label: "Listes" },
] as const

export function AppShell({ children }: Readonly<{ children: React.ReactNode }>) {
  const { user, loading, logout } = useAuth()
  const pathname = usePathname()
  const router = useRouter()

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login")
    }
  }, [loading, user, router])

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-gray-500">Chargement…</div>
  }

  if (!user) {
    return null
  }

  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href))

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-60 shrink-0 flex-col bg-slate-900 text-slate-100">
        <div className="flex items-center justify-between px-4 py-5">
          <span className="text-lg font-bold">Reach My Goals</span>
          <NotificationBell />
        </div>
        <nav className="flex-1 space-y-1 px-2">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={`block rounded-md px-3 py-2 text-sm hover:bg-slate-700 ${
                isActive(link.href) ? "bg-slate-700 font-medium" : ""
              }`}
            >
              {link.label}
            </Link>
          ))}
          <button
            type="button"
            onClick={openGoogleCalendarHome}
            className="block w-full rounded-md px-3 py-2 text-left text-sm hover:bg-slate-700"
          >
            Calendrier ↗
          </button>
          {user.role === UserRole.ADMIN && (
            <Link
              href="/admin/utilisateurs"
              className={`block rounded-md px-3 py-2 text-sm hover:bg-slate-700 ${
                isActive("/admin/utilisateurs") ? "bg-slate-700 font-medium" : ""
              }`}
            >
              Utilisateurs
            </Link>
          )}
        </nav>
        <div className="border-t border-slate-700 p-4 text-sm">
          <div className="font-medium">{user.name}</div>
          <div className="text-xs text-slate-400">{user.role === UserRole.ADMIN ? "Admin" : "Utilisateur"}</div>
          <button
            type="button"
            onClick={() => logout()}
            className="mt-2 text-xs text-slate-300 underline hover:text-white"
          >
            Se déconnecter
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-x-auto p-6">{children}</main>
    </div>
  )
}
