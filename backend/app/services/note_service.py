from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.domain.enums.note_origine import NoteOrigine
from app.domain.enums.target_type import TargetType
from app.models.note import Note


async def list_notes_for_target(
    db: AsyncSession, target_type: TargetType, target_id: int
) -> list[Note]:
    """Liste les notes horodatées d'une fiche (entreprise ou dirigeant), récentes en premier."""
    stmt = (
        select(Note)
        .where(Note.cible_type == target_type, Note.cible_id == target_id)
        .order_by(Note.created_at.desc())
    )
    return list((await db.execute(stmt)).scalars().all())


async def create_note(
    db: AsyncSession,
    target_type: TargetType,
    target_id: int,
    contenu: str,
    created_by_id: int,
    origine: NoteOrigine = NoteOrigine.MANUEL,
    url_source: str | None = None,
) -> Note:
    """Crée une note horodatée sur une fiche cible, sans modifier les champs existants (FR-016)."""
    note = Note(
        contenu=contenu,
        cible_type=target_type,
        cible_id=target_id,
        created_by_id=created_by_id,
        origine=origine,
        url_source=url_source,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return note


async def get_note_or_404(db: AsyncSession, note_id: int) -> Note:
    """Récupère une note par id. Lève NotFoundError si absente."""
    note = await db.get(Note, note_id)
    if not note:
        raise NotFoundError("Note")
    return note


async def update_note(db: AsyncSession, note: Note, contenu: str) -> Note:
    """Modifie le contenu d'une note (FR-057)."""
    note.contenu = contenu
    await db.commit()
    await db.refresh(note)
    return note


async def delete_note(db: AsyncSession, note: Note) -> None:
    """Supprime une note (FR-058)."""
    await db.delete(note)
    await db.commit()
