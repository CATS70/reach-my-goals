import logging
from datetime import UTC, datetime

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.settings import settings
from app.db import async_session_factory
from app.domain.enums.import_status import ImportStatus
from app.domain.enums.user_role import UserRole
from app.models.dirigeant import Dirigeant
from app.models.enrichment_job import EnrichmentJob
from app.models.enrichment_job_error import EnrichmentJobError
from app.models.entreprise import Entreprise
from app.models.user import User
from app.services.entreprise_service import EnrichmentApiError, refresh_dirigeants

logger = logging.getLogger(__name__)

BATCH_SIZE = 20  # commits fréquents : chaque entreprise implique un appel réseau (avec retries)


async def _entreprises_without_dirigeant(db: AsyncSession, current_user: User) -> list[Entreprise]:
    """Entreprises sans aucun dirigeant existant, visibles par l'utilisateur (FR-044).

    Restreinte aux entreprises de `current_user` sauf pour un Admin (FR-004). Ne
    concerne jamais une entreprise ayant déjà au moins un dirigeant : pas de
    vérification de changement pour celles-là (FR-044).
    """
    sans_dirigeant = select(Dirigeant.entreprise_id).distinct()
    stmt = select(Entreprise).where(Entreprise.id.notin_(sans_dirigeant))
    if current_user.role != UserRole.ADMIN:
        stmt = stmt.where(Entreprise.owner_id == current_user.id)
    return list((await db.execute(stmt)).scalars().all())


async def get_enrichment_job_or_404(db: AsyncSession, job_id: int) -> EnrichmentJob:
    """Récupère un job d'enrichissement en masse par id. Lève NotFoundError si absent."""
    job = await db.get(EnrichmentJob, job_id)
    if not job:
        raise NotFoundError("EnrichmentJob")
    return job


async def list_enrichment_job_errors(db: AsyncSession, job_id: int) -> list[EnrichmentJobError]:
    """Liste détaillée des entreprises en échec lors d'un enrichissement en masse (FR-045)."""
    stmt = (
        select(EnrichmentJobError)
        .where(EnrichmentJobError.enrichment_job_id == job_id)
        .order_by(EnrichmentJobError.id)
    )
    return list((await db.execute(stmt)).scalars().all())


async def _process_enrichment_job(
    db: AsyncSession, job_id: int, entreprise_ids: list[int]
) -> None:
    """Traite le job : appelle l'API tierce pour chaque entreprise, une par une.

    Une entreprise en échec (après réessais, FR-010) n'interrompt pas les suivantes :
    elle est enregistrée comme erreur et le traitement continue (FR-045).
    """
    job = await db.get(EnrichmentJob, job_id)
    job.status = ImportStatus.PROCESSING
    await db.commit()

    success = errors = 0
    for i, entreprise_id in enumerate(entreprise_ids, start=1):
        entreprise = await db.get(Entreprise, entreprise_id)
        if entreprise is None:
            continue
        try:
            await refresh_dirigeants(db, entreprise)
            success += 1
        except EnrichmentApiError as exc:
            errors += 1
            db.add(
                EnrichmentJobError(
                    enrichment_job_id=job_id,
                    entreprise_id=entreprise.id,
                    entreprise_nom=entreprise.nom,
                    reason=str(exc),
                )
            )
            logger.warning(
                "Enrichissement en masse échoué entreprise_id=%s job_id=%s", entreprise.id, job_id
            )
        if i % BATCH_SIZE == 0:
            await db.commit()

    await db.commit()
    job = await db.get(EnrichmentJob, job_id)
    job.status = ImportStatus.DONE
    job.success_count = success
    job.error_count = errors
    job.finished_at = datetime.now(UTC)
    await db.commit()


async def _process_enrichment_job_in_background(job_id: int, entreprise_ids: list[int]) -> None:
    """Ouvre sa propre session : la session de la requête est fermée quand ce code s'exécute.

    NFR-007 : une exception inattendue ne doit jamais laisser le job bloqué en
    "processing" indéfiniment — statut neutre qui masquerait un échec total à
    l'utilisateur. Toute exception non gérée par `_process_enrichment_job` (les
    échecs par entreprise via EnrichmentApiError sont déjà gérés à l'intérieur) fait
    donc passer le job en "failed" explicitement, dans une session dédiée.
    """
    try:
        async with async_session_factory() as db:
            await _process_enrichment_job(db, job_id, entreprise_ids)
    except Exception:
        logger.exception("Enrichissement en masse en tâche de fond échoué job_id=%s", job_id)
        async with async_session_factory() as db:
            job = await db.get(EnrichmentJob, job_id)
            if job and job.status != ImportStatus.DONE:
                job.status = ImportStatus.FAILED
                job.finished_at = datetime.now(UTC)
                await db.commit()


async def start_bulk_enrichment(
    db: AsyncSession, background_tasks: BackgroundTasks, current_user: User
) -> EnrichmentJob:
    """Démarre l'enrichissement en masse des dirigeants (FR-044 à FR-046).

    Ne porte que sur les entreprises sans aucun dirigeant existant. Traitement
    synchrone si peu d'entreprises concernées, sinon en tâche de fond (même seuil que
    l'import CSV entreprises, `dirigeant_enrichment_async_threshold`).
    """
    entreprises = await _entreprises_without_dirigeant(db, current_user)
    job = EnrichmentJob(total_entreprises=len(entreprises), created_by_id=current_user.id)
    db.add(job)
    await db.commit()
    await db.refresh(job)

    entreprise_ids = [e.id for e in entreprises]
    if len(entreprises) > settings.dirigeant_enrichment_async_threshold:
        background_tasks.add_task(_process_enrichment_job_in_background, job.id, entreprise_ids)
    else:
        await _process_enrichment_job(db, job.id, entreprise_ids)
        await db.refresh(job)

    return job
