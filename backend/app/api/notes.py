from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.core.exceptions import ForbiddenError
from app.domain.enums.target_type import TargetType
from app.domain.enums.user_role import UserRole
from app.models.note import Note
from app.models.user import User
from app.schemas.note import NoteResponse, NoteUpdate
from app.services import dirigeant_service, entreprise_service, note_service

router = APIRouter(prefix="/notes", tags=["notes"])


async def _check_can_modify(db: DB, note: Note, current_user: User) -> None:
    """Autorise le créateur de la note ou un Admin (FR-057, FR-058).

    Pour le créateur, vérifie aussi qu'il a toujours accès à la fiche cible : un
    transfert de propriété (FR-005) peut lui avoir retiré l'accès à l'entreprise/au
    dirigeant depuis la création de la note, auquel cas il ne doit plus pouvoir la
    modifier/supprimer (seuls le nouveau propriétaire créateur d'autres notes, ou un
    Admin, le pourront désormais).
    """
    if current_user.role == UserRole.ADMIN:
        return
    if note.created_by_id != current_user.id:
        raise ForbiddenError()
    if note.cible_type == TargetType.ENTREPRISE:
        entreprise = await entreprise_service.get_entreprise_or_404(db, note.cible_id)
        entreprise_service.check_ownership(entreprise, current_user)
    else:
        dirigeant = await dirigeant_service.get_dirigeant_or_404(db, note.cible_id)
        entreprise = await entreprise_service.get_entreprise_or_404(db, dirigeant.entreprise_id)
        entreprise_service.check_ownership(entreprise, current_user)


@router.patch(
    "/{note_id}",
    response_model=NoteResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_note(
    note_id: int, data: NoteUpdate, db: DB, current_user: CurrentUser
) -> NoteResponse:
    """Modifie le contenu d'une note (FR-057). Réservé au créateur de la note (s'il a
    toujours accès à la fiche cible) ou à un Admin."""
    note = await note_service.get_note_or_404(db, note_id)
    await _check_can_modify(db, note, current_user)
    return await note_service.update_note(db, note, data.contenu)


@router.delete(
    "/{note_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_note(note_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime une note (FR-058). Réservé au créateur de la note (s'il a toujours
    accès à la fiche cible) ou à un Admin."""
    note = await note_service.get_note_or_404(db, note_id)
    await _check_can_modify(db, note, current_user)
    await note_service.delete_note(db, note)
