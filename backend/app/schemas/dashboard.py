from pydantic import BaseModel

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.domain.enums.tranche_effectif import TrancheEffectif


class StatutCount(BaseModel):
    statut: Statut
    count: int


class PrioriteCount(BaseModel):
    priorite: Priorite
    count: int


class EntrepriseActiviteCount(BaseModel):
    """Nombre d'entreprises pour une activité donnée, au sein d'une tranche d'effectif (FR-038)."""

    activite: str | None
    count: int


class EntrepriseTrancheGroup(BaseModel):
    """Regroupement des entreprises d'une tranche d'effectif, détaillé par activité (FR-038).

    `activite`/`tranche_effectif` à `None` désigne le groupe "Non renseigné" (FR-039).
    """

    tranche_effectif: TrancheEffectif | None
    count: int
    activites: list[EntrepriseActiviteCount]


class DashboardResponse(BaseModel):
    taches_par_statut: list[StatutCount]
    taches_par_priorite: list[PrioriteCount]
    objectifs_par_statut: list[StatutCount]
    objectifs_par_priorite: list[PrioriteCount]
    entreprises_par_tranche_et_activite: list[EntrepriseTrancheGroup]
