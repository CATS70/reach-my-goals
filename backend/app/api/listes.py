from fastapi import APIRouter, Depends

from app.api.deps import DB, CurrentUser
from app.domain.enums.target_type import TargetType
from app.schemas.liste import (
    ListeCreate,
    ListeDuplicateRequest,
    ListeItemCreate,
    ListeItemResponse,
    ListeListItem,
    ListeResponse,
    ListeUpdate,
)
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.services import dirigeant_service, entreprise_service, liste_service, objectif_service
from app.services.authorization import check_owner_or_admin

router = APIRouter(prefix="/listes", tags=["listes"])


async def _get_liste_with_ownership_check(db: DB, liste_id: int, current_user: CurrentUser):
    liste = await liste_service.get_liste_or_404(db, liste_id)
    check_owner_or_admin(liste.owner_id, current_user)
    return liste


async def _check_target_access(
    db: DB, cible_type: TargetType, cible_id: int, current_user: CurrentUser
) -> tuple[str, str | None]:
    """Vérifie que l'utilisateur a accès à l'entreprise/dirigeant qu'il ajoute à une
    liste (FR-072) — indépendamment de l'accès à la liste elle-même. Retourne son nom et
    son activité (celle de l'entreprise elle-même, ou de l'unique entreprise du
    dirigeant), déjà résolus ici pour éviter une seconde requête à la construction de
    la réponse."""
    if cible_type == TargetType.ENTREPRISE:
        entreprise = await entreprise_service.get_entreprise_or_404(db, cible_id)
        entreprise_service.check_ownership(entreprise, current_user)
        return entreprise.nom, entreprise.activite
    dirigeant = await dirigeant_service.get_dirigeant_or_404(db, cible_id)
    entreprise = await entreprise_service.get_entreprise_or_404(db, dirigeant.entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return dirigeant.nom, entreprise.activite


def _to_item_response(row: tuple) -> ListeItemResponse:
    item, entreprise_nom, dirigeant_nom, entreprise_activite, dirigeant_entreprise_activite = row
    return ListeItemResponse(
        id=item.id,
        liste_id=item.liste_id,
        cible_type=item.cible_type,
        cible_id=item.cible_id,
        cible_nom=entreprise_nom or dirigeant_nom or "",
        activite=entreprise_activite if item.cible_type == TargetType.ENTREPRISE else dirigeant_entreprise_activite,
        created_at=item.created_at,
    )


@router.get("/", response_model=PaginatedResponse[ListeListItem])
async def list_listes(
    db: DB,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
    objectif_id: int | None = None,
    q: str | None = None,
) -> PaginatedResponse[ListeListItem]:
    """Liste paginée/triable/filtrable des listes (FR-073)."""
    return await liste_service.list_listes(db, current_user, pagination, objectif_id, q)


@router.post("/", response_model=ListeResponse, status_code=201)
async def create_liste(data: ListeCreate, db: DB, current_user: CurrentUser) -> ListeResponse:
    """Crée une liste (FR-065, FR-066)."""
    if data.objectif_id is not None:
        objectif = await objectif_service.get_objectif_or_404(db, data.objectif_id)
        check_owner_or_admin(objectif.owner_id, current_user)
    return await liste_service.create_liste(db, data, current_user.id)


@router.get(
    "/{liste_id}",
    response_model=ListeResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_liste(liste_id: int, db: DB, current_user: CurrentUser) -> ListeResponse:
    """Consulte une liste (FR-003)."""
    return await _get_liste_with_ownership_check(db, liste_id, current_user)


@router.patch(
    "/{liste_id}",
    response_model=ListeResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def update_liste(
    liste_id: int, data: ListeUpdate, db: DB, current_user: CurrentUser
) -> ListeResponse:
    """Renomme une liste et/ou change son objectif rattaché (FR-071)."""
    liste = await _get_liste_with_ownership_check(db, liste_id, current_user)
    if data.objectif_id is not None:
        objectif = await objectif_service.get_objectif_or_404(db, data.objectif_id)
        check_owner_or_admin(objectif.owner_id, current_user)
    return await liste_service.update_liste(db, liste, data)


@router.delete(
    "/{liste_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_liste(liste_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime une liste (FR-071)."""
    liste = await _get_liste_with_ownership_check(db, liste_id, current_user)
    await liste_service.delete_liste(db, liste)


@router.get(
    "/{liste_id}/items",
    response_model=list[ListeItemResponse],
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def list_liste_items(liste_id: int, db: DB, current_user: CurrentUser) -> list[ListeItemResponse]:
    """Liste les éléments (entreprises/dirigeants) d'une liste."""
    await _get_liste_with_ownership_check(db, liste_id, current_user)
    rows = await liste_service.list_items(db, liste_id)
    return [_to_item_response(row) for row in rows]


@router.post(
    "/{liste_id}/items",
    response_model=ListeItemResponse,
    status_code=201,
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        409: {"description": "Conflict"},
    },
)
async def add_liste_item(
    liste_id: int, data: ListeItemCreate, db: DB, current_user: CurrentUser
) -> ListeItemResponse:
    """Ajoute une entreprise ou un dirigeant à une liste (FR-067, FR-068, FR-069)."""
    await _get_liste_with_ownership_check(db, liste_id, current_user)
    cible_nom, activite = await _check_target_access(db, data.cible_type, data.cible_id, current_user)
    item = await liste_service.add_item(db, liste_id, data.cible_type, data.cible_id)
    return ListeItemResponse(
        id=item.id,
        liste_id=item.liste_id,
        cible_type=item.cible_type,
        cible_id=item.cible_id,
        cible_nom=cible_nom,
        activite=activite,
        created_at=item.created_at,
    )


@router.delete(
    "/{liste_id}/items/{item_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def remove_liste_item(liste_id: int, item_id: int, db: DB, current_user: CurrentUser) -> None:
    """Retire un élément d'une liste (FR-071)."""
    await _get_liste_with_ownership_check(db, liste_id, current_user)
    item = await liste_service.get_item_or_404(db, liste_id, item_id)
    await liste_service.remove_item(db, item)


@router.post(
    "/{liste_id}/duplicate",
    response_model=ListeResponse,
    status_code=201,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def duplicate_liste(
    liste_id: int, data: ListeDuplicateRequest, db: DB, current_user: CurrentUser
) -> ListeResponse:
    """Duplique une liste vers un autre objectif (FR-070)."""
    liste = await _get_liste_with_ownership_check(db, liste_id, current_user)
    if data.objectif_id is not None:
        objectif = await objectif_service.get_objectif_or_404(db, data.objectif_id)
        check_owner_or_admin(objectif.owner_id, current_user)
    return await liste_service.duplicate_liste(db, liste, data.objectif_id, current_user.id)
