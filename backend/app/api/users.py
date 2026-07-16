from fastapi import APIRouter, Depends

from app.api.deps import DB, AdminUser
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.schemas.user import TransferOwnershipRequest, UserCreate, UserResponse
from app.services import user_service

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


@router.get("/", response_model=PaginatedResponse[UserResponse])
async def list_users(
    db: DB, _: AdminUser, pagination: PaginationParams = Depends()
) -> PaginatedResponse[UserResponse]:
    """Liste paginée et triable des comptes utilisateurs (FR-001, FR-035, FR-036)."""
    return await user_service.list_users(db, pagination)


@router.post(
    "/",
    response_model=UserResponse,
    status_code=201,
    responses={409: {"description": "Email already registered"}},
)
async def create_user(data: UserCreate, db: DB, _: AdminUser) -> UserResponse:
    """Crée un compte utilisateur (FR-001). Réservé à l'Admin (EC-003)."""
    return await user_service.create_user(db, data)


@router.post(
    "/{source_user_id}/transfer",
    status_code=204,
    responses={404: {"description": "User not found"}},
)
async def transfer_ownership(
    source_user_id: int, data: TransferOwnershipRequest, db: DB, _: AdminUser
) -> None:
    """Transfère tout ou partie des entités d'un utilisateur vers un autre (FR-005, EC-006)."""
    await user_service.transfer_ownership(db, source_user_id, data)
