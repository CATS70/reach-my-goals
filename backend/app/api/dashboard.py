from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.schemas.dashboard import DashboardResponse
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/", response_model=DashboardResponse)
async def get_dashboard(
    db: DB, current_user: CurrentUser, all_users: bool = False
) -> DashboardResponse:
    """Tâches/objectifs regroupés par statut et priorité (FR-022 à FR-026), et entreprises
    regroupées par tranche d'effectif puis activité (FR-038, FR-039)."""
    return await dashboard_service.get_dashboard(db, current_user, all_users)
