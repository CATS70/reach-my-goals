from fastapi import APIRouter, Depends

from app.api.deps import DB, CurrentUser
from app.schemas.objectif import ObjectifCreate, ObjectifResponse, ObjectifUpdate
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.services import objectif_service
from app.services.authorization import check_owner_or_admin

router = APIRouter(prefix="/objectifs", tags=["objectifs"])


@router.get("/", response_model=PaginatedResponse[ObjectifResponse])
async def list_objectifs(
    db: DB,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
) -> PaginatedResponse[ObjectifResponse]:
    """Liste paginée et triable des objectifs (FR-035, FR-036)."""
    return await objectif_service.list_objectifs(db, current_user, pagination)


@router.post("/", response_model=ObjectifResponse, status_code=201)
async def create_objectif(
    data: ObjectifCreate, db: DB, current_user: CurrentUser
) -> ObjectifResponse:
    """Crée un objectif (FR-020)."""
    return await objectif_service.create_objectif(db, data, current_user.id)


@router.get(
    "/{objectif_id}",
    response_model=ObjectifResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_objectif(objectif_id: int, db: DB, current_user: CurrentUser) -> ObjectifResponse:
    """Consulte un objectif (FR-003)."""
    objectif = await objectif_service.get_objectif_or_404(db, objectif_id)
    check_owner_or_admin(objectif.owner_id, current_user)
    return objectif


@router.patch(
    "/{objectif_id}",
    response_model=ObjectifResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_objectif(
    objectif_id: int, data: ObjectifUpdate, db: DB, current_user: CurrentUser
) -> ObjectifResponse:
    """Modifie un objectif (FR-020, FR-021)."""
    objectif = await objectif_service.get_objectif_or_404(db, objectif_id)
    check_owner_or_admin(objectif.owner_id, current_user)
    return await objectif_service.update_objectif(db, objectif, data)


@router.delete(
    "/{objectif_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_objectif(objectif_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime un objectif (dé-rattache les tâches liées sans les supprimer)."""
    objectif = await objectif_service.get_objectif_or_404(db, objectif_id)
    check_owner_or_admin(objectif.owner_id, current_user)
    await objectif_service.delete_objectif(db, objectif)
