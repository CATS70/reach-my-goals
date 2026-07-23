from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.domain.enums.import_status import ImportStatus


class NotificationItem(BaseModel):
    """Job en échec (total ou partiel) non encore vu par son créateur (NFR-007)."""

    type: Literal["import", "enrichment"]
    id: int
    status: ImportStatus
    total: int
    success_count: int
    error_count: int
    created_at: datetime
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class NotificationSummary(BaseModel):
    unacknowledged_count: int
