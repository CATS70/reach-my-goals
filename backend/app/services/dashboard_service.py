from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums.priorite import Priorite
from app.domain.enums.statut import Statut
from app.domain.enums.tranche_effectif import TrancheEffectif
from app.domain.enums.user_role import UserRole
from app.models.entreprise import Entreprise
from app.models.objectif import Objectif
from app.models.tache import Tache
from app.models.user import User
from app.schemas.dashboard import (
    DashboardResponse,
    EntrepriseActiviteCount,
    EntrepriseTrancheGroup,
    PrioriteCount,
    StatutCount,
)

_TRANCHE_ORDER = {tranche: i for i, tranche in enumerate(TrancheEffectif)}


async def _counts_by_statut(
    db: AsyncSession, model, current_user: User, all_users: bool
) -> list[StatutCount]:
    stmt = select(model.statut, func.count()).group_by(model.statut)
    if not (all_users and current_user.role == UserRole.ADMIN):
        stmt = stmt.where(model.owner_id == current_user.id)
    rows = (await db.execute(stmt)).all()
    counts = dict(rows)
    return [StatutCount(statut=s, count=counts.get(s, 0)) for s in Statut]


async def _counts_by_priorite(
    db: AsyncSession, model, current_user: User, all_users: bool
) -> list[PrioriteCount]:
    stmt = select(model.priorite, func.count()).group_by(model.priorite)
    if not (all_users and current_user.role == UserRole.ADMIN):
        stmt = stmt.where(model.owner_id == current_user.id)
    rows = (await db.execute(stmt)).all()
    counts = dict(rows)
    return [PrioriteCount(priorite=p, count=counts.get(p, 0)) for p in Priorite]


async def _entreprises_par_tranche_et_activite(
    db: AsyncSession, current_user: User
) -> list[EntrepriseTrancheGroup]:
    """Regroupe les entreprises par tranche d'effectif puis par activité (FR-038).

    Comme la liste des entreprises (FR-004), un Admin voit toujours toutes les
    entreprises ici — pas de bascule "tous les utilisateurs" (à la différence des
    widgets tâches/objectifs). Les valeurs absentes forment un groupe "Non renseigné"
    (FR-039) à chaque niveau plutôt que d'être exclues. Les activités de chaque tranche
    sont triées par nombre décroissant d'entreprises (FR-040), à égalité par ordre
    alphabétique, "Non renseigné" en dernier (EC-008).
    """
    stmt = select(Entreprise.tranche_effectif, Entreprise.activite, func.count()).group_by(
        Entreprise.tranche_effectif, Entreprise.activite
    )
    if current_user.role != UserRole.ADMIN:
        stmt = stmt.where(Entreprise.owner_id == current_user.id)
    rows = (await db.execute(stmt)).all()

    by_tranche: dict[TrancheEffectif | None, list[EntrepriseActiviteCount]] = {}
    for tranche, activite, count in rows:
        by_tranche.setdefault(tranche, []).append(
            EntrepriseActiviteCount(activite=activite, count=count)
        )

    def tranche_sort_key(tranche: TrancheEffectif | None) -> tuple[bool, int]:
        return (tranche is None, _TRANCHE_ORDER.get(tranche, -1))

    groups = []
    for tranche in sorted(by_tranche, key=tranche_sort_key):
        activites = sorted(
            by_tranche[tranche],
            key=lambda a: (-a.count, a.activite is None, a.activite or ""),
        )
        groups.append(
            EntrepriseTrancheGroup(
                tranche_effectif=tranche,
                count=sum(a.count for a in activites),
                activites=activites,
            )
        )
    return groups


async def get_dashboard(
    db: AsyncSession, current_user: User, all_users: bool = False
) -> DashboardResponse:
    """all_users (FR-026) n'a d'effet que pour un Admin — ignoré pour un Utilisateur standard.

    N'affecte pas `entreprises_par_tranche_et_activite`, qui suit sa propre règle (FR-038).
    """
    return DashboardResponse(
        taches_par_statut=await _counts_by_statut(db, Tache, current_user, all_users),
        taches_par_priorite=await _counts_by_priorite(db, Tache, current_user, all_users),
        objectifs_par_statut=await _counts_by_statut(db, Objectif, current_user, all_users),
        objectifs_par_priorite=await _counts_by_priorite(db, Objectif, current_user, all_users),
        entreprises_par_tranche_et_activite=await _entreprises_par_tranche_et_activite(
            db, current_user
        ),
    )
