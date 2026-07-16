from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class ModeleImport(Base, TimestampMixin):
    """Mapping de colonnes sauvegardé et réutilisable, partagé entre tous les utilisateurs.

    FR-028, FR-030.
    """

    __tablename__ = "modeles_import"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True)
    mapping_colonnes: Mapped[dict] = mapped_column(JSON)
    delimiteur: Mapped[str] = mapped_column(String(1), default=",")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
