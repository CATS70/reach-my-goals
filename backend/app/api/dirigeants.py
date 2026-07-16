from fastapi import APIRouter, Depends

from app.api.deps import DB, CurrentUser
from app.domain.enums.target_type import TargetType
from app.schemas.dirigeant import (
    DirigeantFilters,
    DirigeantListItem,
    DirigeantResponse,
    DirigeantUpdate,
)
from app.schemas.note import NoteCreate, NoteResponse
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.services import dirigeant_service, entreprise_service, note_service

router = APIRouter(prefix="/dirigeants", tags=["dirigeants"])


async def _get_dirigeant_with_ownership_check(db: DB, dirigeant_id: int, current_user: CurrentUser):
    dirigeant = await dirigeant_service.get_dirigeant_or_404(db, dirigeant_id)
    entreprise = await entreprise_service.get_entreprise_or_404(db, dirigeant.entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return dirigeant


@router.get("/", response_model=PaginatedResponse[DirigeantListItem])
async def list_dirigeants(
    db: DB,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
    nom: str | None = None,
    fonction: str | None = None,
    entreprise: str | None = None,
    telephone: str | None = None,
    email: str | None = None,
) -> PaginatedResponse[DirigeantListItem]:
    """Liste les dirigeants, toutes entreprises confondues, avec tri et filtre par colonne
    (FR-059, FR-060). Restreinte aux dirigeants des entreprises de l'utilisateur, ou à
    l'ensemble pour un Admin (FR-004).
    """
    filters = DirigeantFilters(
        nom=nom, fonction=fonction, entreprise=entreprise, telephone=telephone, email=email
    )
    items, total = await dirigeant_service.list_dirigeants(db, current_user, pagination, filters)
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


@router.get(
    "/{dirigeant_id}",
    response_model=DirigeantResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_dirigeant(dirigeant_id: int, db: DB, current_user: CurrentUser) -> DirigeantResponse:
    """Consulte la fiche d'un dirigeant (FR-003)."""
    return await _get_dirigeant_with_ownership_check(db, dirigeant_id, current_user)


@router.patch(
    "/{dirigeant_id}",
    response_model=DirigeantResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_dirigeant(
    dirigeant_id: int, data: DirigeantUpdate, db: DB, current_user: CurrentUser
) -> DirigeantResponse:
    """Modifie la fiche d'un dirigeant (FR-007)."""
    dirigeant = await _get_dirigeant_with_ownership_check(db, dirigeant_id, current_user)
    return await dirigeant_service.update_dirigeant(db, dirigeant, data)


@router.get(
    "/{dirigeant_id}/notes",
    response_model=list[NoteResponse],
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def list_dirigeant_notes(
    dirigeant_id: int, db: DB, current_user: CurrentUser
) -> list[NoteResponse]:
    """Liste les notes horodatées d'un dirigeant (FR-016)."""
    await _get_dirigeant_with_ownership_check(db, dirigeant_id, current_user)
    return await note_service.list_notes_for_target(db, TargetType.DIRIGEANT, dirigeant_id)


@router.post(
    "/{dirigeant_id}/notes",
    response_model=NoteResponse,
    status_code=201,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def create_dirigeant_note(
    dirigeant_id: int, data: NoteCreate, db: DB, current_user: CurrentUser
) -> NoteResponse:
    """Crée une note manuelle sur une fiche dirigeant (FR-056)."""
    await _get_dirigeant_with_ownership_check(db, dirigeant_id, current_user)
    return await note_service.create_note(
        db, TargetType.DIRIGEANT, dirigeant_id, data.contenu, current_user.id
    )


@router.delete(
    "/{dirigeant_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_dirigeant(dirigeant_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime un dirigeant et ses notes."""
    dirigeant = await _get_dirigeant_with_ownership_check(db, dirigeant_id, current_user)
    await dirigeant_service.delete_dirigeant(db, dirigeant)
