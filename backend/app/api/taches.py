from fastapi import APIRouter, Depends

from app.api.deps import DB, CurrentUser
from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.schemas.tache import TacheCreate, TacheListItem, TacheResponse, TacheUpdate
from app.services import tache_service
from app.services.authorization import check_owner_or_admin

router = APIRouter(prefix="/taches", tags=["taches"])


@router.get("/", response_model=PaginatedResponse[TacheListItem])
async def list_taches(
    db: DB,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
    statut: Statut | None = None,
    priorite: Priorite | None = None,
    objectif_id: int | None = None,
    entreprise_id: int | None = None,
) -> PaginatedResponse[TacheListItem]:
    """Liste paginée et triable des tâches (FR-035, FR-036)."""
    return await tache_service.list_taches(
        db, current_user, pagination, statut, priorite, objectif_id, entreprise_id
    )


@router.post("/", response_model=TacheResponse, status_code=201)
async def create_tache(data: TacheCreate, db: DB, current_user: CurrentUser) -> TacheResponse:
    """Crée une tâche (FR-017 à FR-019)."""
    return await tache_service.create_tache(db, data, current_user.id)


@router.get(
    "/{tache_id}",
    response_model=TacheResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_tache(tache_id: int, db: DB, current_user: CurrentUser) -> TacheResponse:
    """Consulte une tâche (FR-003)."""
    tache = await tache_service.get_tache_or_404(db, tache_id)
    check_owner_or_admin(tache.owner_id, current_user)
    return tache


@router.patch(
    "/{tache_id}",
    response_model=TacheResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_tache(
    tache_id: int, data: TacheUpdate, db: DB, current_user: CurrentUser
) -> TacheResponse:
    """Modifie une tâche."""
    tache = await tache_service.get_tache_or_404(db, tache_id)
    check_owner_or_admin(tache.owner_id, current_user)
    return await tache_service.update_tache(db, tache, data)


@router.delete(
    "/{tache_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_tache(tache_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime une tâche."""
    tache = await tache_service.get_tache_or_404(db, tache_id)
    check_owner_or_admin(tache.owner_id, current_user)
    await tache_service.delete_tache(db, tache)
