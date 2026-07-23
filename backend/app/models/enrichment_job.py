from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums.import_status import ImportStatus
from app.models.base import Base


class EnrichmentJob(Base):
    """Suivi d'un enrichissement en masse des dirigeants (FR-044 à FR-046)."""

    __tablename__ = "enrichment_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[ImportStatus] = mapped_column(default=ImportStatus.PENDING)
    total_entreprises: Mapped[int] = mapped_column(default=0)
    success_count: Mapped[int] = mapped_column(default=0)
    error_count: Mapped[int] = mapped_column(default=0)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # NFR-007 : marque qu'un échec (total ou partiel) a été vu par son créateur —
    # pilote le badge de notification actif, distinct de la simple consultation du
    # rapport détaillé (qui reste disponible mais ne suffit pas à lui seul).
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
