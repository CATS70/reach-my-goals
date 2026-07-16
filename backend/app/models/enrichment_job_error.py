from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EnrichmentJobError(Base):
    """Détail d'une entreprise en échec lors d'un enrichissement en masse (FR-045)."""

    __tablename__ = "enrichment_job_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    enrichment_job_id: Mapped[int] = mapped_column(ForeignKey("enrichment_jobs.id"), index=True)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprises.id"))
    entreprise_nom: Mapped[str] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(String(255))
