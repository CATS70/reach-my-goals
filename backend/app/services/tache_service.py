from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.domain.enums.user_role import UserRole
from app.models.entreprise import Entreprise
from app.models.objectif import Objectif
from app.models.tache import Tache
from app.models.user import User
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.schemas.tache import TacheCreate, TacheListItem, TacheResponse, TacheUpdate

_SORT_COLUMNS = {
    "titre": Tache.titre,
    "statut": Tache.statut,
    "priorite": Tache.priorite,
    "date_echeance": Tache.date_echeance,
    "entreprise_nom": Entreprise.nom,
    "objectif_titre": Objectif.titre,
    "created_at": Tache.created_at,
    # id : seule colonne garantie sans doublon, pour une pagination déterministe
    # (ex. "Tout sélectionner" avant transfert de propriété) — voir entreprise_service.
    "id": Tache.id,
}


async def create_tache(db: AsyncSession, data: TacheCreate, owner_id: int) -> Tache:
    """Crée une tâche (FR-017 à FR-019), propriété de `owner_id`."""
    tache = Tache(**data.model_dump(), owner_id=owner_id)
    db.add(tache)
    await db.commit()
    await db.refresh(tache)
    return tache


async def get_tache_or_404(db: AsyncSession, tache_id: int) -> Tache:
    """Récupère une tâche par id. Lève NotFoundError si absente."""
    tache = await db.get(Tache, tache_id)
    if not tache:
        raise NotFoundError("Tache")
    return tache


async def list_taches(
    db: AsyncSession,
    current_user: User,
    pagination: PaginationParams,
    statut: Statut | None = None,
    priorite: Priorite | None = None,
    objectif_id: int | None = None,
    entreprise_id: int | None = None,
) -> "PaginatedResponse[TacheListItem]":
    """Liste paginée/triable/filtrée des tâches (FR-035, FR-036).

    Restreinte aux tâches de `current_user` sauf pour un Admin. Jointures externes (LEFT
    JOIN) sur entreprise/objectif pour exposer leur nom dans la vue liste — entreprise_id et
    objectif_id sont optionnels (rattachement facultatif, FR-018/FR-019), une jointure interne
    exclurait à tort les tâches sans rattachement.
    """
    base = (
        select(Tache, Entreprise.nom, Objectif.titre)
        .outerjoin(Entreprise, Tache.entreprise_id == Entreprise.id)
        .outerjoin(Objectif, Tache.objectif_id == Objectif.id)
    )
    count_base = select(func.count()).select_from(Tache)
    if current_user.role != UserRole.ADMIN:
        base = base.where(Tache.owner_id == current_user.id)
        count_base = count_base.where(Tache.owner_id == current_user.id)
    if statut is not None:
        base = base.where(Tache.statut == statut)
        count_base = count_base.where(Tache.statut == statut)
    if priorite is not None:
        base = base.where(Tache.priorite == priorite)
        count_base = count_base.where(Tache.priorite == priorite)
    if objectif_id is not None:
        base = base.where(Tache.objectif_id == objectif_id)
        count_base = count_base.where(Tache.objectif_id == objectif_id)
    if entreprise_id is not None:
        base = base.where(Tache.entreprise_id == entreprise_id)
        count_base = count_base.where(Tache.entreprise_id == entreprise_id)

    col = _SORT_COLUMNS.get(pagination.sort_by or "", Tache.created_at)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)

    total = await db.scalar(count_base) or 0
    rows = (
        await db.execute(base.order_by(order).offset(pagination.offset).limit(pagination.limit))
    ).all()
    items = [
        TacheListItem(
            **TacheResponse.model_validate(tache).model_dump(),
            entreprise_nom=entreprise_nom,
            objectif_titre=objectif_titre,
        )
        for tache, entreprise_nom, objectif_titre in rows
    ]
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


async def delete_tache(db: AsyncSession, tache: Tache) -> None:
    """Supprime une tâche."""
    await db.delete(tache)
    await db.commit()


async def update_tache(db: AsyncSession, tache: Tache, data: TacheUpdate) -> Tache:
    """Applique une modification partielle à une tâche."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tache, field, value)
    await db.commit()
    await db.refresh(tache)
    return tache
