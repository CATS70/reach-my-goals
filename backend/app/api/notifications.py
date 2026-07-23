from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.core.exceptions import ValidationFailedError
from app.schemas.notification import NotificationItem, NotificationSummary
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/", response_model=list[NotificationItem])
async def list_notifications(db: DB, current_user: CurrentUser) -> list[NotificationItem]:
    """Jobs de fond en échec (total ou partiel) non encore vus par l'utilisateur (NFR-007)."""
    return await notification_service.list_unacknowledged(db, current_user)


@router.get("/summary", response_model=NotificationSummary)
async def get_summary(db: DB, current_user: CurrentUser) -> NotificationSummary:
    """Compteur léger pour le badge — évite de renvoyer la liste complète à chaque poll."""
    count = await notification_service.count_unacknowledged(db, current_user)
    return NotificationSummary(unacknowledged_count=count)


@router.post(
    "/{notif_type}/{job_id}/acknowledge",
    status_code=204,
    responses={403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def acknowledge(notif_type: str, job_id: int, db: DB, current_user: CurrentUser) -> None:
    """Marque un job comme vu, retire le badge (NFR-007)."""
    if notif_type not in ("import", "enrichment"):
        raise ValidationFailedError("Type de notification invalide")
    await notification_service.acknowledge(db, current_user, notif_type, job_id)
