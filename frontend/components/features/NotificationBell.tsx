"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import { useAuth } from "@/lib/auth-context"
import type { NotificationItem, NotificationSummary } from "@/lib/types"

// NFR-007 : signal actif pour les traitements de fond (import CSV, enrichissement en
// masse) — le badge reste visible sur toutes les pages tant qu'un échec (total ou
// partiel) n'a pas été explicitement vu, indépendamment de la page où le job a été
// lancé. Polling simple (pas de websocket) : cohérent avec NFR-001 (faible charge).
const POLL_INTERVAL_MS = 30_000

const TYPE_LABEL: Record<NotificationItem["type"], string> = {
  import: "Import CSV",
  enrichment: "Enrichissement dirigeants",
}

const TYPE_LINK: Record<NotificationItem["type"], string> = {
  import: "/entreprises/import",
  enrichment: "/entreprises",
}

export function NotificationBell() {
  const { fetcher } = useAuth()
  const [count, setCount] = useState(0)
  const [open, setOpen] = useState(false)
  const [items, setItems] = useState<NotificationItem[]>([])
  const [loadingItems, setLoadingItems] = useState(false)

  const pollSummary = useCallback(() => {
    // Best-effort : si le badge lui-même échoue à se rafraîchir, on ne casse pas le
    // reste de l'app pour autant — il se remettra à jour au prochain poll.
    fetcher<NotificationSummary>("/notifications/summary")
      .then((s) => setCount(s.unacknowledged_count))
      .catch(() => undefined)
  }, [fetcher])

  useEffect(() => {
    pollSummary()
    const id = setInterval(pollSummary, POLL_INTERVAL_MS)
    return () => clearInterval(id)
  }, [pollSummary])

  async function toggleOpen() {
    const next = !open
    setOpen(next)
    if (next) {
      setLoadingItems(true)
      try {
        setItems(await fetcher<NotificationItem[]>("/notifications/"))
      } finally {
        setLoadingItems(false)
      }
    }
  }

  async function acknowledge(item: NotificationItem) {
    await fetcher(`/notifications/${item.type}/${item.id}/acknowledge`, { method: "POST" })
    setItems((prev) => prev.filter((i) => !(i.type === item.type && i.id === item.id)))
    setCount((c) => Math.max(0, c - 1))
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={toggleOpen}
        aria-label={`Notifications${count > 0 ? ` (${count} non lue(s))` : ""}`}
        className="relative rounded-md p-2 text-slate-300 hover:bg-slate-700 hover:text-white"
      >
        <span aria-hidden="true">🔔</span>
        {count > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
            {count}
          </span>
        )}
      </button>
      {open && (
        // left-0 (pas right-0) : le menu latéral ne fait que w-60 (240px), bien moins
        // large que ce dropdown (w-80, 320px) — ancré à droite, il débordait hors de
        // l'écran vers la gauche. Ancré à gauche, il s'ouvre vers la zone de contenu
        // principale, beaucoup plus large.
        <div className="absolute left-0 z-10 mt-2 w-80 rounded-md border border-gray-200 bg-white p-2 text-left shadow-lg">
          {loadingItems ? (
            <p className="p-2 text-sm text-gray-500">Chargement…</p>
          ) : items.length === 0 ? (
            <p className="p-2 text-sm text-gray-500">Aucune notification.</p>
          ) : (
            <ul className="flex flex-col gap-1">
              {items.map((item) => (
                <li
                  key={`${item.type}-${item.id}`}
                  className="rounded-md border border-red-200 bg-red-50 p-2 text-sm text-gray-900"
                >
                  <p className="font-medium">
                    {TYPE_LABEL[item.type]} —{" "}
                    {item.status === "failed"
                      ? "échec complet"
                      : `${item.error_count}/${item.total} en erreur`}
                  </p>
                  <p className="text-xs text-gray-500">
                    {new Date(item.created_at).toLocaleString("fr-FR")}
                  </p>
                  <div className="mt-1 flex gap-3">
                    <Link
                      href={TYPE_LINK[item.type]}
                      className="text-xs text-indigo-600 hover:underline"
                      onClick={() => setOpen(false)}
                    >
                      Voir
                    </Link>
                    <button
                      type="button"
                      onClick={() => acknowledge(item)}
                      className="text-xs text-gray-600 hover:underline"
                    >
                      Marquer comme lu
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
