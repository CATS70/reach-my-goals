from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.entreprise import Entreprise


class Dirigeant(Base, TimestampMixin):
    __tablename__ = "dirigeants"
    __table_args__ = (
        UniqueConstraint("entreprise_id", "nom", name="uq_dirigeants_entreprise_nom"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(150))
    fonction: Mapped[str | None] = mapped_column(String(100), default=None)
    telephone: Mapped[str | None] = mapped_column(String(20), default=None)
    email: Mapped[str | None] = mapped_column(String(255), default=None)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprises.id"), index=True)

    entreprise: Mapped["Entreprise"] = relationship(back_populates="dirigeants")
