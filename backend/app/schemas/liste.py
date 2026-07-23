from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.target_type import TargetType


class ListeCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=200)
    objectif_id: int | None = None

    model_config = ConfigDict(extra="forbid")


class ListeUpdate(BaseModel):
    nom: str | None = Field(None, min_length=1, max_length=200)
    objectif_id: int | None = None

    model_config = ConfigDict(extra="forbid")


class ListeResponse(BaseModel):
    id: int
    nom: str
    objectif_id: int | None
    owner_id: int

    model_config = ConfigDict(from_attributes=True)


class ListeListItem(ListeResponse):
    """Élément de la vue liste des listes (FR-073) : ajoute le titre de l'objectif
    rattaché et le nombre d'éléments, absents de ListeResponse (contrat inchangé
    pour la fiche liste)."""

    objectif_titre: str | None = None
    nb_elements: int = 0

    model_config = ConfigDict(from_attributes=True)


class ListeItemCreate(BaseModel):
    cible_type: TargetType
    cible_id: int

    model_config = ConfigDict(extra="forbid")


class ListeItemResponse(BaseModel):
    id: int
    liste_id: int
    cible_type: TargetType
    cible_id: int
    cible_nom: str
    # Activité de l'entreprise elle-même si cible_type=entreprise, ou de l'unique
    # entreprise du dirigeant si cible_type=dirigeant (FK obligatoire, un dirigeant
    # n'a jamais qu'une seule entreprise dans ce schéma — voir dirigeant.py).
    activite: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ListeDuplicateRequest(BaseModel):
    objectif_id: int | None = None

    model_config = ConfigDict(extra="forbid")
