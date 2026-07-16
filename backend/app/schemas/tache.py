from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut


class TacheCreate(BaseModel):
    titre: str = Field(min_length=1, max_length=200)
    description: str | None = None
    statut: Statut = Statut.A_FAIRE
    priorite: Priorite = Priorite.MOYENNE
    date_echeance: date | None = None
    entreprise_id: int | None = None
    objectif_id: int | None = None

    model_config = ConfigDict(extra="forbid")


class TacheUpdate(BaseModel):
    titre: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    statut: Statut | None = None
    priorite: Priorite | None = None
    date_echeance: date | None = None
    entreprise_id: int | None = None
    objectif_id: int | None = None

    model_config = ConfigDict(extra="forbid")


class TacheResponse(BaseModel):
    id: int
    titre: str
    description: str | None
    statut: Statut
    priorite: Priorite
    date_echeance: date | None
    entreprise_id: int | None
    objectif_id: int | None
    owner_id: int

    model_config = ConfigDict(from_attributes=True)
