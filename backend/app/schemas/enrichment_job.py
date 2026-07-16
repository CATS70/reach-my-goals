from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domain.enums.import_status import ImportStatus


class EnrichmentJobResponse(BaseModel):
    id: int
    status: ImportStatus
    total_entreprises: int
    success_count: int
    error_count: int
    created_at: datetime
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class EnrichmentJobErrorResponse(BaseModel):
    id: int
    entreprise_id: int
    entreprise_nom: str
    reason: str

    model_config = ConfigDict(from_attributes=True)
