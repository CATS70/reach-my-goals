from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut


class ObjectifCreate(BaseModel):
    titre: str = Field(min_length=1, max_length=200)
    description: str | None = None
    statut: Statut = Statut.A_FAIRE
    priorite: Priorite = Priorite.MOYENNE
    date_cible: date | None = None

    model_config = ConfigDict(extra="forbid")


class ObjectifUpdate(BaseModel):
    titre: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    statut: Statut | None = None
    priorite: Priorite | None = None
    date_cible: date | None = None

    model_config = ConfigDict(extra="forbid")


class ObjectifResponse(BaseModel):
    id: int
    titre: str
    description: str | None
    statut: Statut
    priorite: Priorite
    date_cible: date | None
    owner_id: int

    model_config = ConfigDict(from_attributes=True)
