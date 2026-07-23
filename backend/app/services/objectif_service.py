from typing import Any

from sqlalchemy import asc, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.domain.enums.user_role import UserRole
from app.models.liste import Liste
from app.models.objectif import Objectif
from app.models.tache import Tache
from app.models.user import User
from app.schemas.objectif import ObjectifCreate, ObjectifUpdate
from app.schemas.pagination import PaginatedResponse, PaginationParams

_SORT_COLUMNS = {
    "titre": Objectif.titre,
    "statut": Objectif.statut,
    "priorite": Objectif.priorite,
    "date_cible": Objectif.date_cible,
    "created_at": Objectif.created_at,
    # id : seule colonne garantie sans doublon, pour une pagination déterministe
    # (ex. "Tout sélectionner" avant transfert de propriété) — voir entreprise_service.
    "id": Objectif.id,
}


async def create_objectif(db: AsyncSession, data: ObjectifCreate, owner_id: int) -> Objectif:
    """Crée un objectif (FR-020), propriété de `owner_id`."""
    objectif = Objectif(**data.model_dump(), owner_id=owner_id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)
    return objectif


async def get_objectif_or_404(db: AsyncSession, objectif_id: int) -> Objectif:
    """Récupère un objectif par id. Lève NotFoundError si absent."""
    objectif = await db.get(Objectif, objectif_id)
    if not objectif:
        raise NotFoundError("Objectif")
    return objectif


async def list_objectifs(
    db: AsyncSession, current_user: User, pagination: PaginationParams
) -> "PaginatedResponse[Any]":
    """Liste paginée/triable des objectifs (FR-035, FR-036).

    Restreinte aux objectifs de `current_user` sauf pour un Admin.
    """
    base = select(Objectif)
    count_base = select(func.count()).select_from(Objectif)
    if current_user.role != UserRole.ADMIN:
        base = base.where(Objectif.owner_id == current_user.id)
        count_base = count_base.where(Objectif.owner_id == current_user.id)

    col = _SORT_COLUMNS.get(pagination.sort_by or "", Objectif.created_at)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)

    total = await db.scalar(count_base) or 0
    items = list(
        (await db.execute(base.order_by(order).offset(pagination.offset).limit(pagination.limit)))
        .scalars()
        .all()
    )
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


async def delete_objectif(db: AsyncSession, objectif: Objectif) -> None:
    """Supprime un objectif et dé-rattache ses tâches et listes liées (sans les supprimer)."""
    await db.execute(update(Tache).where(Tache.objectif_id == objectif.id).values(objectif_id=None))
    await db.execute(update(Liste).where(Liste.objectif_id == objectif.id).values(objectif_id=None))
    await db.delete(objectif)
    await db.commit()


async def update_objectif(db: AsyncSession, objectif: Objectif, data: ObjectifUpdate) -> Objectif:
    """Applique une modification partielle à un objectif (FR-020, FR-021)."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(objectif, field, value)
    await db.commit()
    await db.refresh(objectif)
    return objectif
