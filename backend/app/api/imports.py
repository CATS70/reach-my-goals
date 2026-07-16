import json

from fastapi import APIRouter, BackgroundTasks, Form, HTTPException, Request, UploadFile

from app.api.deps import DB, CurrentUser
from app.core.settings import settings
from app.schemas.enrichment_job import EnrichmentJobErrorResponse, EnrichmentJobResponse
from app.schemas.import_job import (
    ImportJobResponse,
    ImportRequest,
    ImportRowErrorResponse,
    ModeleImportCreate,
    ModeleImportResponse,
)
from app.services import csv_import_service, dirigeant_enrichment_service

router = APIRouter(prefix="/imports", tags=["imports"])


@router.get("/modeles", response_model=list[ModeleImportResponse])
async def list_modeles(db: DB, _: CurrentUser) -> list[ModeleImportResponse]:
    """Liste les modèles de mapping existants, partagés entre utilisateurs (FR-028)."""
    return await csv_import_service.list_modeles(db)


@router.post("/modeles", response_model=ModeleImportResponse, status_code=201)
async def create_modele(
    data: ModeleImportCreate, db: DB, current_user: CurrentUser
) -> ModeleImportResponse:
    """Sauvegarde un mapping de colonnes comme modèle réutilisable (FR-030)."""
    return await csv_import_service.create_modele(db, data, current_user.id)


@router.post(
    "/entreprises",
    response_model=ImportJobResponse,
    status_code=202,
    responses={413: {"description": "File too large"}, 422: {"description": "Invalid file"}},
)
async def create_import(
    request: Request,
    file: UploadFile,
    background_tasks: BackgroundTasks,
    db: DB,
    current_user: CurrentUser,
    mapping: str = Form(...),
    delimiter: str = Form(","),
) -> ImportJobResponse:
    """Démarre un import CSV d'entreprises (FR-027 à FR-033)."""
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    if file.content_type not in ("text/csv", "application/vnd.ms-excel", "text/plain"):
        raise HTTPException(status_code=422, detail="Le fichier doit être un CSV")

    try:
        parsed_mapping = json.loads(mapping)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="Mapping JSON invalide") from exc

    validated = ImportRequest.model_validate({"mapping": parsed_mapping, "delimiter": delimiter})

    return await csv_import_service.start_import(
        db, background_tasks, file, validated.mapping, validated.delimiter, current_user.id
    )


@router.get(
    "/entreprises/{job_id}",
    response_model=ImportJobResponse,
    responses={404: {"description": "Not found"}},
)
async def get_import_status(job_id: int, db: DB, _: CurrentUser) -> ImportJobResponse:
    """Consulte le statut et le résumé d'un import (FR-031, FR-032)."""
    return await csv_import_service.get_import_job_or_404(db, job_id)


@router.get(
    "/entreprises/{job_id}/errors",
    response_model=list[ImportRowErrorResponse],
    responses={404: {"description": "Not found"}},
)
async def list_import_errors(job_id: int, db: DB, _: CurrentUser) -> list[ImportRowErrorResponse]:
    """Liste détaillée des lignes rejetées avec leur raison (FR-032)."""
    await csv_import_service.get_import_job_or_404(db, job_id)
    return await csv_import_service.list_import_errors(db, job_id)


@router.post("/dirigeants", response_model=EnrichmentJobResponse, status_code=202)
async def start_dirigeants_enrichment(
    background_tasks: BackgroundTasks, db: DB, current_user: CurrentUser
) -> EnrichmentJobResponse:
    """Démarre l'enrichissement en masse des dirigeants (FR-044 à FR-046).

    Ne concerne que les entreprises sans aucun dirigeant existant, parmi celles de
    l'utilisateur (toutes pour un Admin, FR-004).
    """
    return await dirigeant_enrichment_service.start_bulk_enrichment(
        db, background_tasks, current_user
    )


@router.get(
    "/dirigeants/{job_id}",
    response_model=EnrichmentJobResponse,
    responses={404: {"description": "Not found"}},
)
async def get_dirigeants_enrichment_status(
    job_id: int, db: DB, _: CurrentUser
) -> EnrichmentJobResponse:
    """Consulte le statut et le résumé d'un enrichissement en masse (FR-044, FR-046)."""
    return await dirigeant_enrichment_service.get_enrichment_job_or_404(db, job_id)


@router.get(
    "/dirigeants/{job_id}/errors",
    response_model=list[EnrichmentJobErrorResponse],
    responses={404: {"description": "Not found"}},
)
async def list_dirigeants_enrichment_errors(
    job_id: int, db: DB, _: CurrentUser
) -> list[EnrichmentJobErrorResponse]:
    """Liste détaillée des entreprises en échec lors d'un enrichissement en masse (FR-045)."""
    await dirigeant_enrichment_service.get_enrichment_job_or_404(db, job_id)
    return await dirigeant_enrichment_service.list_enrichment_job_errors(db, job_id)
