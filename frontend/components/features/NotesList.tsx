"use client"

import { useState } from "react"
import { useAuth } from "@/lib/auth-context"
import { ApiError } from "@/lib/api"
import { UserRole, type Note, type TargetType } from "@/lib/types"
import { Button } from "@/components/ui/Button"
import { TextAreaField } from "@/components/ui/Field"

const TARGET_ROUTE: Record<TargetType, string> = {
  entreprise: "entreprises",
  dirigeant: "dirigeants",
}

// Le backend valide déjà le schéma (extension.py), mais une note existante en base
// pourrait avoir été créée avant ce contrôle — jamais rendre une URL non http(s) comme
// href (risque XSS via "javascript:").
function isSafeUrl(url: string): boolean {
  return /^https?:\/\//i.test(url)
}

type Props = Readonly<{
  notes: Note[]
  targetType: TargetType
  targetId: number
  onChange: (notes: Note[]) => void
}>

export function NotesList({ notes, targetType, targetId, onChange }: Props) {
  const { fetcher, user } = useAuth()
  const [newContenu, setNewContenu] = useState("")
  const [creating, setCreating] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editContenu, setEditContenu] = useState("")
  const [error, setError] = useState<string | null>(null)

  function canEdit(note: Note): boolean {
    return user !== null && (user.id === note.created_by_id || user.role === UserRole.ADMIN)
  }

  function describeError(err: unknown, fallback: string): string {
    return err instanceof ApiError ? err.message : fallback
  }

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!newContenu.trim()) return
    setCreating(true)
    setError(null)
    try {
      const created = await fetcher<Note>(`/${TARGET_ROUTE[targetType]}/${targetId}/notes`, {
        method: "POST",
        body: { contenu: newContenu },
      })
      onChange([created, ...notes])
      setNewContenu("")
    } catch (err) {
      setError(describeError(err, "L'ajout de la note a échoué."))
    } finally {
      setCreating(false)
    }
  }

  function startEdit(note: Note) {
    setEditingId(note.id)
    setEditContenu(note.contenu)
    setError(null)
  }

  async function handleUpdate(noteId: number) {
    if (!editContenu.trim()) return
    setError(null)
    try {
      const updated = await fetcher<Note>(`/notes/${noteId}`, {
        method: "PATCH",
        body: { contenu: editContenu },
      })
      onChange(notes.map((n) => (n.id === noteId ? updated : n)))
      setEditingId(null)
    } catch (err) {
      setError(describeError(err, "La modification de la note a échoué."))
    }
  }

  async function handleDelete(noteId: number) {
    if (!window.confirm("Supprimer cette note ?")) return
    setError(null)
    try {
      await fetcher(`/notes/${noteId}`, { method: "DELETE" })
      onChange(notes.filter((n) => n.id !== noteId))
    } catch (err) {
      setError(describeError(err, "La suppression de la note a échoué."))
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <form onSubmit={handleCreate} className="flex flex-col gap-2">
        <TextAreaField
          id="new-note"
          label="Nouvelle note"
          rows={2}
          value={newContenu}
          onChange={(e) => setNewContenu(e.target.value)}
        />
        <div>
          <Button type="submit" variant="secondary" disabled={creating || !newContenu.trim()}>
            {creating ? "Ajout…" : "Ajouter la note"}
          </Button>
        </div>
      </form>

      {error && <p className="alert-error">{error}</p>}

      {notes.length === 0 ? (
        <p className="text-sm text-gray-500">Aucune note pour l’instant.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {notes.map((note) => (
            <li key={note.id} className="rounded-md border border-gray-200 bg-gray-50 p-3 text-sm">
              {editingId === note.id ? (
                <div className="flex flex-col gap-2">
                  <TextAreaField
                    id={`edit-note-${note.id}`}
                    label="Modifier la note"
                    rows={2}
                    value={editContenu}
                    onChange={(e) => setEditContenu(e.target.value)}
                  />
                  <div className="flex gap-2">
                    <Button onClick={() => handleUpdate(note.id)} disabled={!editContenu.trim()}>
                      Enregistrer
                    </Button>
                    <Button variant="secondary" onClick={() => setEditingId(null)}>
                      Annuler
                    </Button>
                  </div>
                </div>
              ) : (
                <>
                  <p className="whitespace-pre-wrap">{note.contenu}</p>
                  {note.url_source && isSafeUrl(note.url_source) && (
                    <a
                      href={note.url_source}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 block truncate text-xs text-indigo-600 hover:underline"
                    >
                      Source : {note.url_source}
                    </a>
                  )}
                  <div className="mt-1 flex items-center justify-between">
                    <p className="text-xs text-gray-400">
                      {new Date(note.created_at).toLocaleString("fr-FR")}
                    </p>
                    {canEdit(note) && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          className="text-xs text-indigo-600 hover:underline"
                          onClick={() => startEdit(note)}
                        >
                          Modifier
                        </button>
                        <button
                          type="button"
                          className="text-xs text-red-600 hover:underline"
                          onClick={() => handleDelete(note.id)}
                        >
                          Supprimer
                        </button>
                      </div>
                    )}
                  </div>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
