from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums.target_type import TargetType
from app.models.base import Base


class ListeItem(Base):
    """Élément d'une liste : une entreprise ou un dirigeant, référencé de façon
    polymorphe comme les notes (cible_type/cible_id, voir app/models/note.py).

    Contrainte d'unicité (FR-069) : un même élément ne peut apparaître deux fois
    dans la même liste."""

    __tablename__ = "liste_items"
    __table_args__ = (
        UniqueConstraint("liste_id", "cible_type", "cible_id", name="uq_liste_items_cible"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Pas de ondelete DB : comme pour les notes/dirigeants/tâches ailleurs dans ce
    # projet, le nettoyage des lignes liées à une suppression se fait explicitement
    # dans la couche service (voir liste_service.delete_liste), pas au niveau base.
    liste_id: Mapped[int] = mapped_column(ForeignKey("listes.id"), index=True)
    cible_type: Mapped[TargetType] = mapped_column()
    cible_id: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
