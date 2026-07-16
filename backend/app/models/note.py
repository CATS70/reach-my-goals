from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums.note_origine import NoteOrigine
from app.domain.enums.target_type import TargetType
from app.models.base import Base


class Note(Base):
    """Note horodatée issue de l'extension Chrome ou saisie manuelle (FR-054, FR-056).

    Modifiable et supprimable par son créateur (created_by_id) ou par un Admin
    (FR-057, FR-058), quelle que soit l'origine (manuel ou extension)."""

    __tablename__ = "notes"
    __table_args__ = (Index("ix_notes_cible", "cible_type", "cible_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    contenu: Mapped[str] = mapped_column(Text)
    cible_type: Mapped[TargetType] = mapped_column()
    cible_id: Mapped[int] = mapped_column()
    origine: Mapped[NoteOrigine] = mapped_column(default=NoteOrigine.MANUEL)
    url_source: Mapped[str | None] = mapped_column(String(2048), default=None)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
