from typing import Any

from sqlalchemy import asc, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.entreprise import Entreprise
from app.models.objectif import Objectif
from app.models.tache import Tache
from app.models.user import User
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.schemas.user import TransferOwnershipRequest, UserCreate
from app.services.auth_service import email_exists, hash_password

_SORT_COLUMNS = {
    "name": User.name,
    "email": User.email,
    "role": User.role,
    "created_at": User.created_at,
}


async def create_user(db: AsyncSession, data: UserCreate) -> User:
    """Crée un compte utilisateur (FR-001).

    Lève ConflictError si l'email est déjà utilisé.
    """
    if await email_exists(db, data.email):
        raise ConflictError("Email already registered")
    user = User(
        email=data.email,
        name=data.name,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def list_users(db: AsyncSession, pagination: PaginationParams) -> "PaginatedResponse[Any]":
    """Liste paginée et triable des comptes utilisateurs (FR-001, FR-035, FR-036)."""
    col = _SORT_COLUMNS.get(pagination.sort_by or "", User.created_at)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)
    total = await db.scalar(select(func.count()).select_from(User)) or 0
    items_stmt = select(User).order_by(order).offset(pagination.offset).limit(pagination.limit)
    items = list((await db.execute(items_stmt)).scalars().all())
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


async def get_user_or_404(db: AsyncSession, user_id: int) -> User:
    """Récupère un utilisateur par id. Lève NotFoundError si absent."""
    user = await db.get(User, user_id)
    if not user:
        raise NotFoundError("User")
    return user


async def transfer_ownership(
    db: AsyncSession, source_user_id: int, data: TransferOwnershipRequest
) -> None:
    """Transfère uniquement les entités sélectionnées appartenant déjà au source.

    FR-005, EC-006.
    """
    await get_user_or_404(db, source_user_id)
    await get_user_or_404(db, data.target_user_id)

    if data.entreprise_ids:
        await db.execute(
            update(Entreprise)
            .where(Entreprise.id.in_(data.entreprise_ids), Entreprise.owner_id == source_user_id)
            .values(owner_id=data.target_user_id)
        )
    if data.tache_ids:
        await db.execute(
            update(Tache)
            .where(Tache.id.in_(data.tache_ids), Tache.owner_id == source_user_id)
            .values(owner_id=data.target_user_id)
        )
    if data.objectif_ids:
        await db.execute(
            update(Objectif)
            .where(Objectif.id.in_(data.objectif_ids), Objectif.owner_id == source_user_id)
            .values(owner_id=data.target_user_id)
        )
    await db.commit()
