from sqlalchemy import and_, asc, desc, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.exceptions import ConflictError, NotFoundError
from app.domain.enums.target_type import TargetType
from app.domain.enums.user_role import UserRole
from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.liste import Liste
from app.models.liste_item import ListeItem
from app.models.objectif import Objectif
from app.models.user import User
from app.schemas.liste import ListeCreate, ListeListItem, ListeResponse, ListeUpdate
from app.schemas.pagination import PaginatedResponse, PaginationParams

_ITEM_COUNT = (
    select(func.count(ListeItem.id))
    .where(ListeItem.liste_id == Liste.id)
    .correlate(Liste)
    .scalar_subquery()
)

_SORT_COLUMNS = {
    "nom": Liste.nom,
    "objectif_titre": Objectif.titre,
    "nb_elements": _ITEM_COUNT,
    "created_at": Liste.created_at,
    # id : seule colonne garantie sans doublon, pour une pagination déterministe.
    "id": Liste.id,
}


async def create_liste(db: AsyncSession, data: ListeCreate, owner_id: int) -> Liste:
    """Crée une liste (FR-065, FR-066), propriété de `owner_id`."""
    liste = Liste(**data.model_dump(), owner_id=owner_id)
    db.add(liste)
    await db.commit()
    await db.refresh(liste)
    return liste


async def get_liste_or_404(db: AsyncSession, liste_id: int) -> Liste:
    """Récupère une liste par id. Lève NotFoundError si absente."""
    liste = await db.get(Liste, liste_id)
    if not liste:
        raise NotFoundError("Liste")
    return liste


async def list_listes(
    db: AsyncSession,
    current_user: User,
    pagination: PaginationParams,
    objectif_id: int | None = None,
    q: str | None = None,
) -> "PaginatedResponse[ListeListItem]":
    """Liste paginée/triable/filtrée des listes (FR-035, FR-036, FR-073).

    Restreinte aux listes de `current_user` sauf pour un Admin. Jointure externe sur
    Objectif (rattachement optionnel, FR-066) pour exposer son titre dans la vue liste.
    """
    base = select(Liste, Objectif.titre, _ITEM_COUNT).outerjoin(
        Objectif, Liste.objectif_id == Objectif.id
    )
    count_base = select(func.count()).select_from(Liste)
    if current_user.role != UserRole.ADMIN:
        base = base.where(Liste.owner_id == current_user.id)
        count_base = count_base.where(Liste.owner_id == current_user.id)
    if objectif_id is not None:
        base = base.where(Liste.objectif_id == objectif_id)
        count_base = count_base.where(Liste.objectif_id == objectif_id)
    if q:
        base = base.where(Liste.nom.ilike(f"%{q}%"))
        count_base = count_base.where(Liste.nom.ilike(f"%{q}%"))

    col = _SORT_COLUMNS.get(pagination.sort_by or "", Liste.created_at)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)

    total = await db.scalar(count_base) or 0
    rows = (
        await db.execute(base.order_by(order).offset(pagination.offset).limit(pagination.limit))
    ).all()
    items = [
        ListeListItem(
            **ListeResponse.model_validate(liste).model_dump(),
            objectif_titre=objectif_titre,
            nb_elements=nb_elements,
        )
        for liste, objectif_titre, nb_elements in rows
    ]
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


async def update_liste(db: AsyncSession, liste: Liste, data: ListeUpdate) -> Liste:
    """Applique une modification partielle à une liste (renommage, changement d'objectif)."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(liste, field, value)
    await db.commit()
    await db.refresh(liste)
    return liste


async def delete_liste(db: AsyncSession, liste: Liste) -> None:
    """Supprime une liste et ses éléments (FR-071)."""
    await db.execute(delete(ListeItem).where(ListeItem.liste_id == liste.id))
    await db.delete(liste)
    await db.commit()


async def list_items(
    db: AsyncSession, liste_id: int
) -> list[tuple[ListeItem, str | None, str | None, str | None, str | None]]:
    """Éléments d'une liste avec le nom résolu de leur cible (entreprise ou dirigeant) et
    son activité, récents en premier. Jointure externe conditionnée par cible_type — un
    seul des deux noms/activités "entreprise" est renseigné par ligne, comme pour les
    notes (voir note_service). `DirigeantEntreprise` résout l'activité de l'unique
    entreprise d'un dirigeant (FK obligatoire, voir models/dirigeant.py)."""
    DirigeantEntreprise = aliased(Entreprise)
    stmt = (
        select(ListeItem, Entreprise.nom, Dirigeant.nom, Entreprise.activite, DirigeantEntreprise.activite)
        .outerjoin(
            Entreprise,
            and_(ListeItem.cible_type == TargetType.ENTREPRISE, ListeItem.cible_id == Entreprise.id),
        )
        .outerjoin(
            Dirigeant,
            and_(ListeItem.cible_type == TargetType.DIRIGEANT, ListeItem.cible_id == Dirigeant.id),
        )
        .outerjoin(DirigeantEntreprise, DirigeantEntreprise.id == Dirigeant.entreprise_id)
        .where(ListeItem.liste_id == liste_id)
        .order_by(ListeItem.created_at.desc())
    )
    return list((await db.execute(stmt)).all())


async def add_item(db: AsyncSession, liste_id: int, cible_type: TargetType, cible_id: int) -> ListeItem:
    """Ajoute un élément à une liste (FR-067, FR-068).

    Lève ConflictError si cet élément est déjà dans la liste (FR-069) : pas d'ajout
    silencieux en double, l'utilisateur doit avoir un retour explicite.
    """
    existing = await db.scalar(
        select(ListeItem.id).where(
            ListeItem.liste_id == liste_id,
            ListeItem.cible_type == cible_type,
            ListeItem.cible_id == cible_id,
        )
    )
    if existing:
        raise ConflictError("Cet élément est déjà dans cette liste.")
    item = ListeItem(liste_id=liste_id, cible_type=cible_type, cible_id=cible_id)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


async def get_item_or_404(db: AsyncSession, liste_id: int, item_id: int) -> ListeItem:
    """Récupère un élément d'une liste par id. Lève NotFoundError si absent (ou si
    l'id appartient à une autre liste)."""
    item = await db.scalar(
        select(ListeItem).where(ListeItem.id == item_id, ListeItem.liste_id == liste_id)
    )
    if not item:
        raise NotFoundError("Élément de liste")
    return item


async def remove_item(db: AsyncSession, item: ListeItem) -> None:
    """Retire un élément d'une liste (FR-071)."""
    await db.delete(item)
    await db.commit()


async def duplicate_liste(
    db: AsyncSession, source: Liste, objectif_id: int | None, owner_id: int
) -> Liste:
    """Duplique une liste : copie nommée "Copie de <nom>", mêmes éléments, rattachée à
    l'objectif choisi par l'utilisateur (FR-070). La liste d'origine reste inchangée."""
    rows = (
        await db.execute(select(ListeItem.cible_type, ListeItem.cible_id).where(ListeItem.liste_id == source.id))
    ).all()
    copie = Liste(nom=f"Copie de {source.nom}", objectif_id=objectif_id, owner_id=owner_id)
    db.add(copie)
    await db.flush()
    for cible_type, cible_id in rows:
        db.add(ListeItem(liste_id=copie.id, cible_type=cible_type, cible_id=cible_id))
    await db.commit()
    await db.refresh(copie)
    return copie
