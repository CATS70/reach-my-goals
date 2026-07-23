from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.objectif import Objectif


class Liste(Base, TimestampMixin):
    """Liste nommée d'entreprises et/ou de dirigeants, rattachable à un objectif
    (FR-065, FR-066)."""

    __tablename__ = "listes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    objectif_id: Mapped[int | None] = mapped_column(
        ForeignKey("objectifs.id"), index=True, default=None
    )
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    objectif: Mapped["Objectif | None"] = relationship(back_populates="listes")
