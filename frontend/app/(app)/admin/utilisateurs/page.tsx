"use client"

import { useCallback, useEffect, useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { UserRole, type Entreprise, type Objectif, type PaginatedResponse, type Tache, type User } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { SelectField, TextField } from "@/components/ui/Field"
import { Pagination } from "@/components/ui/Pagination"
import { SortableHeader } from "@/components/ui/SortableHeader"

type TransferForm = { targetUserId: string; entrepriseIds: string; tacheIds: string; objectifIds: string }
const EMPTY_TRANSFER: TransferForm = { targetUserId: "", entrepriseIds: "", tacheIds: "", objectifIds: "" }

export default function GestionUtilisateursPage() {
  const { user: me, fetcher } = useAuth()
  const [data, setData] = useState<PaginatedResponse<User> | null>(null)
  const [allUsers, setAllUsers] = useState<User[]>([])
  const [page, setPage] = useState(1)
  const [sortBy, setSortBy] = useState("created_at")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc")
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [createForm, setCreateForm] = useState<{ email: string; name: string; password: string; role: UserRole }>(
    { email: "", name: "", password: "", role: UserRole.USER }
  )
  const [transferringUserId, setTransferringUserId] = useState<number | null>(null)
  const [transferForm, setTransferForm] = useState<TransferForm>(EMPTY_TRANSFER)
  const [createError, setCreateError] = useState<string | null>(null)
  const [selectingAll, setSelectingAll] = useState<"entreprises" | "taches" | "objectifs" | null>(null)
  const [selectAllError, setSelectAllError] = useState<string | null>(null)
  const [transferError, setTransferError] = useState<string | null>(null)
  const [transferring, setTransferring] = useState(false)

  const load = useCallback(() => {
    if (me?.role !== UserRole.ADMIN) return
    const params = new URLSearchParams({ page: String(page), size: "20", sort_by: sortBy, sort_order: sortOrder })
    fetcher<PaginatedResponse<User>>(`/admin/users/?${params.toString()}`).then(setData).catch(() => undefined)
    fetcher<PaginatedResponse<User>>("/admin/users/?size=100").then((r) => setAllUsers(r.items)).catch(() => undefined)
  }, [fetcher, me, page, sortBy, sortOrder])

  useEffect(() => { load() }, [load])

  if (me?.role !== UserRole.ADMIN) {
    return <p className="alert-error">Accès réservé à l’Admin.</p>
  }

  function handleSort(field: string, order: "asc" | "desc") {
    setSortBy(field)
    setSortOrder(order)
    setPage(1)
  }

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCreateError(null)
    try {
      await fetcher("/admin/users/", {
        method: "POST",
        body: { email: createForm.email, name: createForm.name, password: createForm.password, role: createForm.role },
      })
      setShowCreateForm(false)
      setCreateForm({ email: "", name: "", password: "", role: UserRole.USER })
      load()
    } catch {
      setCreateError("Erreur de création (email déjà utilisé ?)")
    }
  }

  async function selectAll(type: "entreprises" | "taches" | "objectifs") {
    // La taille de page est plafonnée à 100 côté backend (PaginationParams) : on
    // parcourt donc toutes les pages plutôt que de demander une seule page géante
    // (size=1000 était rejeté en 422, "Tout sélectionner" doit rester exhaustif
    // même au-delà de 100 éléments, pas silencieusement tronqué).
    // Tri explicite par id (seule colonne garantie unique) : contrairement au tri
    // par défaut (created_at), qui peut être identique pour des centaines de lignes
    // d'un même lot d'import CSV, id garantit un parcours de toutes les pages sans
    // trou ni doublon — l'ordre d'affichage n'a ici aucune importance, seule
    // l'exhaustivité de la liste d'ids compte.
    const endpoint = type === "entreprises" ? "/entreprises/" : `/${type}/`
    setSelectingAll(type)
    setSelectAllError(null)
    try {
      const ids: number[] = []
      let page = 1
      let pages = 1
      do {
        const result = await fetcher<PaginatedResponse<Entreprise | Tache | Objectif>>(
          `${endpoint}?size=100&page=${page}&sort_by=id&sort_order=asc`
        )
        for (const item of result.items) {
          if (item.owner_id === transferringUserId) ids.push(item.id)
        }
        pages = result.pages
        page += 1
      } while (page <= pages)
      const joined = ids.join(",")
      if (ids.length === 0) {
        setSelectAllError(
          "Aucun élément trouvé pour cet utilisateur (vérifiez que c'est bien le bon propriétaire source)."
        )
      }
      if (type === "entreprises") setTransferForm((f) => ({ ...f, entrepriseIds: joined }))
      else if (type === "taches") setTransferForm((f) => ({ ...f, tacheIds: joined }))
      else setTransferForm((f) => ({ ...f, objectifIds: joined }))
    } catch (err) {
      setSelectAllError(
        err instanceof ApiError ? err.message : "La sélection a échoué (problème réseau ou serveur)."
      )
    } finally {
      setSelectingAll(null)
    }
  }

  async function handleTransfer(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!transferringUserId) return
    setTransferring(true)
    setTransferError(null)
    const parse = (s: string) => s.split(",").map(Number).filter(Boolean)
    try {
      await fetcher(`/admin/users/${transferringUserId}/transfer`, {
        method: "POST",
        body: {
          target_user_id: Number(transferForm.targetUserId),
          entreprise_ids: parse(transferForm.entrepriseIds),
          tache_ids: parse(transferForm.tacheIds),
          objectif_ids: parse(transferForm.objectifIds),
        },
      })
      setTransferringUserId(null)
      setTransferForm(EMPTY_TRANSFER)
    } catch (err) {
      setTransferError(err instanceof ApiError ? err.message : "Le transfert a échoué.")
    } finally {
      setTransferring(false)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Gestion des utilisateurs</h1>
        <Button onClick={() => setShowCreateForm((v) => !v)}>Nouvel utilisateur</Button>
      </div>

      {showCreateForm && (
        <form onSubmit={handleCreate} className="card grid max-w-md grid-cols-2 gap-3">
          <TextField id="email" label="Email" type="email" required value={createForm.email}
            onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })} />
          <TextField id="name" label="Nom" required value={createForm.name}
            onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} />
          <TextField id="password" label="Mot de passe" type="password" required value={createForm.password}
            onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })} />
          <SelectField id="role" label="Rôle" value={createForm.role}
            onChange={(e) => setCreateForm({ ...createForm, role: e.target.value as UserRole })}>
            <option value={UserRole.USER}>Utilisateur</option>
            <option value={UserRole.ADMIN}>Admin</option>
          </SelectField>
          {createError && <p className="alert-error col-span-2">{createError}</p>}
          <div className="col-span-2"><Button type="submit">Créer</Button></div>
        </form>
      )}

      <div className="card overflow-x-auto">
        <table className="table-base">
          <thead>
            <tr>
              <SortableHeader label="Nom" field="name" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Email" field="email" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <SortableHeader label="Rôle" field="role" sortBy={sortBy} sortOrder={sortOrder} onSort={handleSort} />
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((u) => (
              <tr key={u.id}>
                <td>{u.name}</td>
                <td>{u.email}</td>
                <td>{u.role === UserRole.ADMIN ? "Admin" : "Utilisateur"}</td>
                <td>
                  <Button variant="secondary" onClick={() => { setTransferringUserId(u.id); setTransferForm(EMPTY_TRANSFER) }}>
                    Transférer la propriété
                  </Button>
                </td>
              </tr>
            ))}
            {data && data.items.length === 0 && (
              <tr><td colSpan={4} className="text-center text-gray-500">Aucun utilisateur.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onPage={setPage} />}

      {transferringUserId !== null && (
        <form onSubmit={handleTransfer} className="card flex flex-col gap-3">
          <h2 className="text-base font-semibold">
            Transférer les entités de {allUsers.find((u) => u.id === transferringUserId)?.name}
          </h2>
          <SelectField id="target" label="Destinataire" required value={transferForm.targetUserId}
            onChange={(e) => setTransferForm({ ...transferForm, targetUserId: e.target.value })}>
            <option value="">— Sélectionner —</option>
            {allUsers.filter((u) => u.id !== transferringUserId).map((u) => (
              <option key={u.id} value={u.id}>{u.name}</option>
            ))}
          </SelectField>
          <div>
            <TextField id="entreprise_ids" label="IDs entreprises (séparés par ,)" value={transferForm.entrepriseIds}
              onChange={(e) => setTransferForm({ ...transferForm, entrepriseIds: e.target.value })} />
            <button type="button" onClick={() => selectAll("entreprises")} disabled={selectingAll !== null}
              className="text-xs text-indigo-600 underline disabled:text-gray-400">
              {selectingAll === "entreprises" ? "Sélection en cours…" : "Tout sélectionner"}
            </button>
          </div>
          <div>
            <TextField id="tache_ids" label="IDs tâches (séparés par ,)" value={transferForm.tacheIds}
              onChange={(e) => setTransferForm({ ...transferForm, tacheIds: e.target.value })} />
            <button type="button" onClick={() => selectAll("taches")} disabled={selectingAll !== null}
              className="text-xs text-indigo-600 underline disabled:text-gray-400">
              {selectingAll === "taches" ? "Sélection en cours…" : "Tout sélectionner"}
            </button>
          </div>
          <div>
            <TextField id="objectif_ids" label="IDs objectifs (séparés par ,)" value={transferForm.objectifIds}
              onChange={(e) => setTransferForm({ ...transferForm, objectifIds: e.target.value })} />
            <button type="button" onClick={() => selectAll("objectifs")} disabled={selectingAll !== null}
              className="text-xs text-indigo-600 underline disabled:text-gray-400">
              {selectingAll === "objectifs" ? "Sélection en cours…" : "Tout sélectionner"}
            </button>
          </div>
          {selectAllError && <p className="alert-error">{selectAllError}</p>}
          {transferError && <p className="alert-error">{transferError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={transferring}>{transferring ? "Transfert…" : "Transférer"}</Button>
            <Button variant="secondary" type="button" onClick={() => setTransferringUserId(null)}>Annuler</Button>
          </div>
        </form>
      )}
    </div>
  )
}
