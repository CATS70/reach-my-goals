from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ImportRowError(Base):
    """Détail d'une ligne rejetée lors d'un import (FR-032)."""

    __tablename__ = "import_row_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_job_id: Mapped[int] = mapped_column(ForeignKey("import_jobs.id"), index=True)
    row_number: Mapped[int] = mapped_column()
    raw_data: Mapped[dict] = mapped_column(JSON)
    reason: Mapped[str] = mapped_column(String(255))
