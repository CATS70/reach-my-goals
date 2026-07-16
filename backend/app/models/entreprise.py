from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums.tranche_effectif import TrancheEffectif
from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.dirigeant import Dirigeant


class Entreprise(Base, TimestampMixin):
    __tablename__ = "entreprises"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    siren_siret: Mapped[str] = mapped_column(String(14), unique=True, index=True)
    adresse: Mapped[str | None] = mapped_column(String(255), default=None)
    code_postal: Mapped[str | None] = mapped_column(String(5), default=None)
    ville: Mapped[str | None] = mapped_column(String(100), default=None)
    tranche_effectif: Mapped[TrancheEffectif | None] = mapped_column(default=None)
    code_naf: Mapped[str | None] = mapped_column(String(6), default=None)
    activite: Mapped[str | None] = mapped_column(String(200), default=None)
    telephone: Mapped[str | None] = mapped_column(String(20), default=None)
    site_web: Mapped[str | None] = mapped_column(String(255), default=None)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    dirigeants: Mapped[list["Dirigeant"]] = relationship(back_populates="entreprise")
