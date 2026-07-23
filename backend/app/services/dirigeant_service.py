import csv
import io

from sqlalchemy import asc, delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.enums.target_type import TargetType
from app.domain.enums.user_role import UserRole
from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.liste_item import ListeItem
from app.models.note import Note
from app.models.user import User
from app.schemas.dirigeant import (
    DirigeantCreate,
    DirigeantFilters,
    DirigeantListItem,
    DirigeantResponse,
    DirigeantUpdate,
)
from app.schemas.pagination import PaginationParams

_SORT_COLUMNS = {
    "nom": Dirigeant.nom,
    "fonction": Dirigeant.fonction,
    "entreprise": Entreprise.nom,
    "telephone": Dirigeant.telephone,
    "email": Dirigeant.email,
}


async def list_dirigeants_for_entreprise(db: AsyncSession, entreprise_id: int) -> list[Dirigeant]:
    """Liste les dirigeants d'une entreprise, triés par nom."""
    stmt = select(Dirigeant).where(Dirigeant.entreprise_id == entreprise_id).order_by(Dirigeant.nom)
    return list((await db.execute(stmt)).scalars().all())


def _build_dirigeant_filter_conditions(filters: DirigeantFilters | None) -> list:
    """Traduit les filtres par colonne de la vue liste des dirigeants en conditions SQL (FR-060)."""
    if filters is None:
        return []
    conditions = []
    if filters.nom:
        conditions.append(Dirigeant.nom.ilike(f"%{filters.nom}%"))
    if filters.fonction:
        conditions.append(Dirigeant.fonction.ilike(f"%{filters.fonction}%"))
    if filters.entreprise:
        conditions.append(Entreprise.nom.ilike(f"%{filters.entreprise}%"))
    if filters.telephone:
        conditions.append(Dirigeant.telephone.ilike(f"%{filters.telephone}%"))
    if filters.email:
        conditions.append(Dirigeant.email.ilike(f"%{filters.email}%"))
    return conditions


async def list_dirigeants(
    db: AsyncSession,
    current_user: User,
    pagination: PaginationParams,
    filters: DirigeantFilters | None = None,
) -> tuple[list[DirigeantListItem], int]:
    """Liste paginée/triable/filtrée des dirigeants, toutes entreprises confondues (FR-059,
    FR-060). Restreinte aux dirigeants des entreprises de `current_user` sauf pour un Admin
    (même règle de visibilité que la liste entreprises, FR-004)."""
    base_stmt = select(Dirigeant, Entreprise.nom).join(
        Entreprise, Dirigeant.entreprise_id == Entreprise.id
    )
    count_stmt = select(func.count()).select_from(Dirigeant).join(
        Entreprise, Dirigeant.entreprise_id == Entreprise.id
    )
    if current_user.role != UserRole.ADMIN:
        base_stmt = base_stmt.where(Entreprise.owner_id == current_user.id)
        count_stmt = count_stmt.where(Entreprise.owner_id == current_user.id)

    for condition in _build_dirigeant_filter_conditions(filters):
        base_stmt = base_stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    total = await db.scalar(count_stmt)

    col = _SORT_COLUMNS.get(pagination.sort_by or "", Dirigeant.nom)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)
    items_stmt = base_stmt.order_by(order).offset(pagination.offset).limit(pagination.limit)
    rows = (await db.execute(items_stmt)).all()

    items = [
        DirigeantListItem(
            **DirigeantResponse.model_validate(dirigeant).model_dump(),
            entreprise_nom=entreprise_nom,
        )
        for dirigeant, entreprise_nom in rows
    ]
    return items, total or 0


async def list_dirigeants_for_entreprises(
    db: AsyncSession, entreprise_ids: list[int]
) -> dict[int, list[Dirigeant]]:
    """Récupère en un seul appel les dirigeants de plusieurs entreprises, groupés par entreprise.

    Utilisé par l'export CSV (FR-042) pour éviter une requête par entreprise (N+1).
    """
    if not entreprise_ids:
        return {}
    stmt = (
        select(Dirigeant)
        .where(Dirigeant.entreprise_id.in_(entreprise_ids))
        .order_by(Dirigeant.entreprise_id, Dirigeant.nom)
    )
    grouped: dict[int, list[Dirigeant]] = {}
    for dirigeant in (await db.execute(stmt)).scalars().all():
        grouped.setdefault(dirigeant.entreprise_id, []).append(dirigeant)
    return grouped


def build_dirigeants_csv(
    entreprises: list[Entreprise],
    dirigeants_by_entreprise_id: dict[int, list[Dirigeant]],
    complete: bool,
) -> str:
    """Génère le CSV (délimiteur ";") des dirigeants des entreprises filtrées (FR-047).

    Même périmètre que l'export entreprises (FR-042) : une entreprise sans dirigeant ne
    produit simplement aucune ligne (EC-011). `complete=True` inclut toutes les colonnes
    du dirigeant en plus du nom de l'entreprise ; `complete=False` se limite à
    nom + entreprise (pas de champ prénom distinct dans le modèle).
    """
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    if complete:
        writer.writerow(["entreprise", "nom", "fonction", "telephone", "email"])
    else:
        writer.writerow(["nom", "entreprise"])

    for entreprise in entreprises:
        for dirigeant in dirigeants_by_entreprise_id.get(entreprise.id, []):
            if complete:
                writer.writerow(
                    [
                        entreprise.nom,
                        dirigeant.nom,
                        dirigeant.fonction or "",
                        dirigeant.telephone or "",
                        dirigeant.email or "",
                    ]
                )
            else:
                writer.writerow([dirigeant.nom, entreprise.nom])
    return output.getvalue()


async def create_dirigeant(
    db: AsyncSession, entreprise: Entreprise, data: DirigeantCreate
) -> Dirigeant:
    """Ajoute un dirigeant manuellement à une entreprise (FR-007).

    Lève ConflictError si un dirigeant du même nom existe déjà pour cette entreprise.
    """
    existing = await db.scalar(
        select(Dirigeant.id).where(
            Dirigeant.entreprise_id == entreprise.id, Dirigeant.nom == data.nom
        )
    )
    if existing:
        raise ConflictError("Un dirigeant avec ce nom existe déjà pour cette entreprise")
    dirigeant = Dirigeant(**data.model_dump(), entreprise_id=entreprise.id)
    db.add(dirigeant)
    await db.commit()
    await db.refresh(dirigeant)
    return dirigeant


async def get_dirigeant_or_404(db: AsyncSession, dirigeant_id: int) -> Dirigeant:
    """Récupère un dirigeant par id. Lève NotFoundError si absent."""
    dirigeant = await db.get(Dirigeant, dirigeant_id)
    if not dirigeant:
        raise NotFoundError("Dirigeant")
    return dirigeant


async def delete_dirigeant(db: AsyncSession, dirigeant: Dirigeant) -> None:
    """Supprime un dirigeant, ses notes associées et les éléments de liste (FR-069)
    qui le référencent."""
    await db.execute(
        delete(Note).where(Note.cible_type == TargetType.DIRIGEANT, Note.cible_id == dirigeant.id)
    )
    await db.execute(
        delete(ListeItem).where(
            ListeItem.cible_type == TargetType.DIRIGEANT, ListeItem.cible_id == dirigeant.id
        )
    )
    await db.delete(dirigeant)
    await db.commit()


async def update_dirigeant(
    db: AsyncSession, dirigeant: Dirigeant, data: DirigeantUpdate
) -> Dirigeant:
    """Applique une modification partielle à une fiche dirigeant (FR-007)."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(dirigeant, field, value)
    await db.commit()
    await db.refresh(dirigeant)
    return dirigeant
