from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.liste import Liste
    from app.models.tache import Tache


class Objectif(Base, TimestampMixin):
    __tablename__ = "objectifs"

    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    statut: Mapped[Statut] = mapped_column(default=Statut.A_FAIRE)
    priorite: Mapped[Priorite] = mapped_column(default=Priorite.MOYENNE)
    date_cible: Mapped[date | None] = mapped_column(default=None)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    taches: Mapped[list["Tache"]] = relationship(back_populates="objectif")
    listes: Mapped[list["Liste"]] = relationship(back_populates="objectif")
