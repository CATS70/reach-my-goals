from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import DB, CurrentUser
from app.domain.enums.target_type import TargetType
from app.domain.enums.tranche_effectif import TrancheEffectif
from app.schemas.dirigeant import DirigeantCreate, DirigeantResponse
from app.schemas.entreprise import (
    EntrepriseCreate,
    EntrepriseFilters,
    EntrepriseResponse,
    EntrepriseUpdate,
)
from app.schemas.note import NoteCreate, NoteResponse
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.services import dirigeant_service, entreprise_service, note_service

router = APIRouter(prefix="/entreprises", tags=["entreprises"])


@router.get("/", response_model=PaginatedResponse[EntrepriseResponse])
async def list_entreprises(
    db: DB,
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(),
    q: str | None = None,
    siren_siret: str | None = None,
    ville: str | None = None,
    tranche_effectif: TrancheEffectif | None = None,
    activite: str | None = None,
    code_naf: str | None = None,
    created_at: str | None = None,
    tranche_effectif_vide: bool = False,
    activite_vide: bool = False,
) -> PaginatedResponse[EntrepriseResponse]:
    """Liste les entreprises de l'utilisateur, ou toutes pour un Admin (FR-004, FR-037).

    `q` filtre par nom (FR-034) ; les autres paramètres filtrent chacun leur colonne
    correspondante dans la vue liste (FR-037). `tranche_effectif_vide`/`activite_vide`
    filtrent sur une valeur absente (FR-039, utilisé par le drill-down du tableau de
    bord entreprises, FR-038).
    """
    filters = EntrepriseFilters(
        siren_siret=siren_siret,
        ville=ville,
        tranche_effectif=tranche_effectif,
        activite=activite,
        code_naf=code_naf,
        created_at=created_at,
        tranche_effectif_vide=tranche_effectif_vide,
        activite_vide=activite_vide,
    )
    items, total = await entreprise_service.list_entreprises(
        db, current_user, pagination, q, filters
    )
    return PaginatedResponse.create(items, total, pagination.page, pagination.size)


@router.post("/", response_model=EntrepriseResponse, status_code=201)
async def create_entreprise(
    data: EntrepriseCreate, db: DB, current_user: CurrentUser
) -> EntrepriseResponse:
    """Crée une fiche entreprise (FR-006)."""
    return await entreprise_service.create_entreprise(db, data, current_user.id)


@router.get(
    "/export",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "Fichier CSV"}},
)
async def export_entreprises(
    db: DB,
    current_user: CurrentUser,
    q: str | None = None,
    siren_siret: str | None = None,
    ville: str | None = None,
    tranche_effectif: TrancheEffectif | None = None,
    activite: str | None = None,
    code_naf: str | None = None,
    created_at: str | None = None,
    tranche_effectif_vide: bool = False,
    activite_vide: bool = False,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
) -> Response:
    """Exporte en CSV (délimiteur ";") les entreprises filtrées et leurs dirigeants.

    FR-042, FR-043. Mêmes paramètres de filtre que la liste (FR-034, FR-037), mais porte
    sur l'intégralité des résultats correspondants, pas seulement la page affichée.
    Doit être déclarée avant `/{entreprise_id}` pour que "export" ne soit pas interprété
    comme un identifiant.
    """
    filters = EntrepriseFilters(
        siren_siret=siren_siret,
        ville=ville,
        tranche_effectif=tranche_effectif,
        activite=activite,
        code_naf=code_naf,
        created_at=created_at,
        tranche_effectif_vide=tranche_effectif_vide,
        activite_vide=activite_vide,
    )
    entreprises = await entreprise_service.list_all_entreprises_for_export(
        db, current_user, sort_by, sort_order, q, filters
    )
    dirigeants_by_entreprise = await dirigeant_service.list_dirigeants_for_entreprises(
        db, [e.id for e in entreprises]
    )
    csv_content = entreprise_service.build_entreprises_csv(entreprises, dirigeants_by_entreprise)
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=entreprises.csv"},
    )


@router.get(
    "/export-dirigeants",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "Fichier CSV"}},
)
async def export_dirigeants(
    db: DB,
    current_user: CurrentUser,
    complete: bool = True,
    q: str | None = None,
    siren_siret: str | None = None,
    ville: str | None = None,
    tranche_effectif: TrancheEffectif | None = None,
    activite: str | None = None,
    code_naf: str | None = None,
    created_at: str | None = None,
    tranche_effectif_vide: bool = False,
    activite_vide: bool = False,
    sort_by: str | None = None,
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
) -> Response:
    """Exporte en CSV (délimiteur ";") les dirigeants des entreprises filtrées (FR-047).

    Même périmètre que l'export entreprises (FR-042) : porte sur l'intégralité des
    entreprises correspondant aux filtres actifs, pas seulement la page affichée ; une
    entreprise sans dirigeant ne produit aucune ligne (EC-011). `complete=true` (défaut)
    inclut toutes les colonnes du dirigeant ; `complete=false` se limite à nom + entreprise.
    Doit être déclarée avant `/{entreprise_id}` pour que "export-dirigeants" ne soit pas
    interprété comme un identifiant.
    """
    filters = EntrepriseFilters(
        siren_siret=siren_siret,
        ville=ville,
        tranche_effectif=tranche_effectif,
        activite=activite,
        code_naf=code_naf,
        created_at=created_at,
        tranche_effectif_vide=tranche_effectif_vide,
        activite_vide=activite_vide,
    )
    entreprises = await entreprise_service.list_all_entreprises_for_export(
        db, current_user, sort_by, sort_order, q, filters
    )
    dirigeants_by_entreprise = await dirigeant_service.list_dirigeants_for_entreprises(
        db, [e.id for e in entreprises]
    )
    csv_content = dirigeant_service.build_dirigeants_csv(
        entreprises, dirigeants_by_entreprise, complete
    )
    filename = "dirigeants.csv" if complete else "dirigeants-minimal.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get(
    "/{entreprise_id}",
    response_model=EntrepriseResponse,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_entreprise(
    entreprise_id: int, db: DB, current_user: CurrentUser
) -> EntrepriseResponse:
    """Consulte une fiche entreprise (FR-003, AC-002)."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return entreprise


@router.patch(
    "/{entreprise_id}",
    response_model=EntrepriseResponse,
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        422: {"description": "Validation error"},
    },
)
async def update_entreprise(
    entreprise_id: int, data: EntrepriseUpdate, db: DB, current_user: CurrentUser
) -> EntrepriseResponse:
    """Modifie une fiche entreprise (FR-006, EC-001)."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await entreprise_service.update_entreprise(db, entreprise, data)


@router.get(
    "/{entreprise_id}/dirigeants",
    response_model=list[DirigeantResponse],
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def list_dirigeants(
    entreprise_id: int, db: DB, current_user: CurrentUser
) -> list[DirigeantResponse]:
    """Liste les dirigeants d'une entreprise."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await dirigeant_service.list_dirigeants_for_entreprise(db, entreprise_id)


@router.post(
    "/{entreprise_id}/dirigeants",
    response_model=DirigeantResponse,
    status_code=201,
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        409: {"description": "Duplicate"},
    },
)
async def create_dirigeant(
    entreprise_id: int, data: DirigeantCreate, db: DB, current_user: CurrentUser
) -> DirigeantResponse:
    """Ajoute un dirigeant manuellement à une entreprise (FR-007)."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await dirigeant_service.create_dirigeant(db, entreprise, data)


@router.post(
    "/{entreprise_id}/refresh-dirigeants",
    response_model=list[DirigeantResponse],
    responses={
        403: {"description": "Forbidden"},
        404: {"description": "Not found"},
        502: {"description": "Enrichment API unavailable"},
    },
)
async def refresh_dirigeants(
    entreprise_id: int, db: DB, current_user: CurrentUser
) -> list[DirigeantResponse]:
    """Récupère les dirigeants via l'API tierce d'enrichissement.

    FR-008 à FR-011, AC-004, AC-005.
    """
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await entreprise_service.refresh_dirigeants(db, entreprise)


@router.get(
    "/{entreprise_id}/notes",
    response_model=list[NoteResponse],
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def list_entreprise_notes(
    entreprise_id: int, db: DB, current_user: CurrentUser
) -> list[NoteResponse]:
    """Liste les notes horodatées d'une entreprise (FR-016)."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await note_service.list_notes_for_target(db, TargetType.ENTREPRISE, entreprise_id)


@router.post(
    "/{entreprise_id}/notes",
    response_model=NoteResponse,
    status_code=201,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def create_entreprise_note(
    entreprise_id: int, data: NoteCreate, db: DB, current_user: CurrentUser
) -> NoteResponse:
    """Crée une note manuelle sur une fiche entreprise (FR-056)."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return await note_service.create_note(
        db, TargetType.ENTREPRISE, entreprise_id, data.contenu, current_user.id
    )


@router.delete(
    "/{entreprise_id}",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_entreprise(entreprise_id: int, db: DB, current_user: CurrentUser) -> None:
    """Supprime une entreprise et ses dirigeants, notes et tâches rattachées."""
    entreprise = await entreprise_service.get_entreprise_or_404(db, entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    await entreprise_service.delete_entreprise(db, entreprise)
