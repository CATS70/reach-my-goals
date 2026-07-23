from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums.import_status import ImportStatus
from app.models.base import Base


class ImportJob(Base):
    """Suivi d'un import en masse d'entreprises (FR-027 à FR-033)."""

    __tablename__ = "import_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[ImportStatus] = mapped_column(default=ImportStatus.PENDING)
    delimiter: Mapped[str] = mapped_column(String(1))
    column_mapping: Mapped[dict] = mapped_column(JSON)
    total_rows: Mapped[int] = mapped_column(default=0)
    success_count: Mapped[int] = mapped_column(default=0)
    error_count: Mapped[int] = mapped_column(default=0)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # NFR-007 : marque qu'un échec (total ou partiel) a été vu par son créateur —
    # pilote le badge de notification actif, distinct de la simple consultation du
    # rapport détaillé (qui reste disponible mais ne suffit pas à lui seul).
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
