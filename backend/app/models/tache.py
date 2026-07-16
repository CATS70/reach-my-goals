from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.objectif import Objectif


class Tache(Base, TimestampMixin):
    __tablename__ = "taches"

    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    statut: Mapped[Statut] = mapped_column(default=Statut.A_FAIRE)
    priorite: Mapped[Priorite] = mapped_column(default=Priorite.MOYENNE)
    date_echeance: Mapped[date | None] = mapped_column(default=None)
    entreprise_id: Mapped[int | None] = mapped_column(
        ForeignKey("entreprises.id"), index=True, default=None
    )
    objectif_id: Mapped[int | None] = mapped_column(
        ForeignKey("objectifs.id"), index=True, default=None
    )
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    objectif: Mapped["Objectif"] = relationship(back_populates="taches")
