from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.domain.enums.import_status import ImportStatus
from app.models.enrichment_job import EnrichmentJob
from app.models.import_job import ImportJob
from app.models.user import User
from app.schemas.notification import NotificationItem


def _unacknowledged_condition(model):
    return or_(model.status == ImportStatus.FAILED, model.error_count > 0)


async def list_unacknowledged(db: AsyncSession, user: User) -> list[NotificationItem]:
    """Jobs en échec (total ou partiel) créés par `user`, pas encore vus (NFR-007)."""
    import_stmt = select(ImportJob).where(
        ImportJob.created_by_id == user.id,
        ImportJob.acknowledged_at.is_(None),
        _unacknowledged_condition(ImportJob),
    )
    enrichment_stmt = select(EnrichmentJob).where(
        EnrichmentJob.created_by_id == user.id,
        EnrichmentJob.acknowledged_at.is_(None),
        _unacknowledged_condition(EnrichmentJob),
    )
    import_jobs = (await db.execute(import_stmt)).scalars().all()
    enrichment_jobs = (await db.execute(enrichment_stmt)).scalars().all()

    items = [
        NotificationItem(
            type="import",
            id=j.id,
            status=j.status,
            total=j.total_rows,
            success_count=j.success_count,
            error_count=j.error_count,
            created_at=j.created_at,
            finished_at=j.finished_at,
        )
        for j in import_jobs
    ] + [
        NotificationItem(
            type="enrichment",
            id=j.id,
            status=j.status,
            total=j.total_entreprises,
            success_count=j.success_count,
            error_count=j.error_count,
            created_at=j.created_at,
            finished_at=j.finished_at,
        )
        for j in enrichment_jobs
    ]
    items.sort(key=lambda i: i.created_at, reverse=True)
    return items


async def count_unacknowledged(db: AsyncSession, user: User) -> int:
    return len(await list_unacknowledged(db, user))


async def acknowledge(db: AsyncSession, user: User, notif_type: str, job_id: int) -> None:
    """Marque un job comme vu. Réservé à son créateur (FR-003, même principe)."""
    model = ImportJob if notif_type == "import" else EnrichmentJob
    job = await db.get(model, job_id)
    if not job:
        raise NotFoundError("Notification")
    if job.created_by_id != user.id:
        raise ForbiddenError()
    job.acknowledged_at = datetime.now(UTC)
    await db.commit()
