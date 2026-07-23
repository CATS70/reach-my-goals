import asyncio
import csv
import io
import logging

import httpx
from sqlalchemy import asc, delete, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, NotFoundError
from app.core.settings import settings
from app.domain.enums.target_type import TargetType
from app.domain.enums.user_role import UserRole
from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.liste_item import ListeItem
from app.models.note import Note
from app.models.tache import Tache
from app.models.user import User
from app.schemas.entreprise import EntrepriseCreate, EntrepriseFilters, EntrepriseUpdate
from app.schemas.pagination import PaginationParams
from app.services.authorization import check_owner_or_admin

logger = logging.getLogger(__name__)

_SORT_COLUMNS = {
    "nom": Entreprise.nom,
    "siren_siret": Entreprise.siren_siret,
    "ville": Entreprise.ville,
    "tranche_effectif": Entreprise.tranche_effectif,
    "activite": Entreprise.activite,
    "code_naf": Entreprise.code_naf,
    "created_at": Entreprise.created_at,
    # id : seule colonne garantie sans doublon — permet à un appelant qui a besoin
    # d'énumérer tous les résultats sans trou ni répétition (ex. "Tout sélectionner"
    # avant transfert de propriété) de paginer de façon déterministe, plutôt que de
    # trier par une colonne pouvant contenir de nombreuses valeurs égales (ex.
    # created_at identique pour tout un lot d'import CSV).
    "id": Entreprise.id,
}


class EnrichmentApiError(AppError):
    status_code = 502


async def create_entreprise(db: AsyncSession, data: EntrepriseCreate, owner_id: int) -> Entreprise:
    """Crée une fiche entreprise (FR-006), propriété de `owner_id`."""
    entreprise = Entreprise(**data.model_dump(), owner_id=owner_id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    return entreprise


async def get_entreprise_or_404(db: AsyncSession, entreprise_id: int) -> Entreprise:
    """Récupère une entreprise par id. Lève NotFoundError si absente."""
    entreprise = await db.get(Entreprise, entreprise_id)
    if not entreprise:
        raise NotFoundError("Entreprise")
    return entreprise


def check_ownership(entreprise: Entreprise, current_user: User) -> None:
    """Lève ForbiddenError si l'utilisateur n'est ni propriétaire ni Admin (FR-003)."""
    check_owner_or_admin(entreprise.owner_id, current_user)


def _build_filter_conditions(filters: EntrepriseFilters | None) -> list:
    """Traduit les filtres par colonne de la liste des entreprises en conditions SQL (FR-037)."""
    if filters is None:
        return []
    conditions = []
    if filters.siren_siret:
        conditions.append(Entreprise.siren_siret.ilike(f"%{filters.siren_siret}%"))
    if filters.ville:
        conditions.append(Entreprise.ville.ilike(f"%{filters.ville}%"))
    if filters.tranche_effectif_vide:
        conditions.append(Entreprise.tranche_effectif.is_(None))
    elif filters.tranche_effectif:
        conditions.append(Entreprise.tranche_effectif == filters.tranche_effectif)
    if filters.activite_vide:
        conditions.append(Entreprise.activite.is_(None))
    elif filters.activite:
        conditions.append(Entreprise.activite.ilike(f"%{filters.activite}%"))
    if filters.code_naf:
        conditions.append(Entreprise.code_naf.ilike(f"%{filters.code_naf}%"))
    if filters.created_at:
        conditions.append(
            func.to_char(Entreprise.created_at, "YYYY-MM-DD").ilike(f"%{filters.created_at}%")
        )
    return conditions


async def list_entreprises(
    db: AsyncSession,
    current_user: User,
    pagination: PaginationParams,
    q: str | None = None,
    filters: EntrepriseFilters | None = None,
) -> tuple[list[Entreprise], int]:
    """Liste paginée/triable/filtrée des entreprises (FR-004, FR-034 à FR-036).

    Restreinte aux entreprises de `current_user` sauf pour un Admin.
    """
    base_stmt = select(Entreprise)
    count_stmt = select(func.count()).select_from(Entreprise)
    if current_user.role != UserRole.ADMIN:
        base_stmt = base_stmt.where(Entreprise.owner_id == current_user.id)
        count_stmt = count_stmt.where(Entreprise.owner_id == current_user.id)
    if q:
        base_stmt = base_stmt.where(Entreprise.nom.ilike(f"%{q}%"))
        count_stmt = count_stmt.where(Entreprise.nom.ilike(f"%{q}%"))

    for condition in _build_filter_conditions(filters):
        base_stmt = base_stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    total = await db.scalar(count_stmt)

    col = _SORT_COLUMNS.get(pagination.sort_by or "", Entreprise.created_at)
    order = asc(col) if pagination.sort_order == "asc" else desc(col)
    items_stmt = base_stmt.order_by(order).offset(pagination.offset).limit(pagination.limit)
    items = list((await db.execute(items_stmt)).scalars().all())

    return items, total or 0


async def list_all_entreprises_for_export(
    db: AsyncSession,
    current_user: User,
    sort_by: str | None,
    sort_order: str,
    q: str | None = None,
    filters: EntrepriseFilters | None = None,
) -> list[Entreprise]:
    """Liste non paginée des entreprises filtrées, pour l'export CSV (FR-042).

    Mêmes règles de visibilité (FR-004) et de filtrage (FR-034, FR-037) que
    `list_entreprises`, mais sans pagination : l'export porte sur l'intégralité des
    résultats correspondant aux filtres actifs, pas seulement une page.
    """
    stmt = select(Entreprise)
    if current_user.role != UserRole.ADMIN:
        stmt = stmt.where(Entreprise.owner_id == current_user.id)
    if q:
        stmt = stmt.where(Entreprise.nom.ilike(f"%{q}%"))
    for condition in _build_filter_conditions(filters):
        stmt = stmt.where(condition)

    col = _SORT_COLUMNS.get(sort_by or "", Entreprise.created_at)
    order = asc(col) if sort_order == "asc" else desc(col)
    return list((await db.execute(stmt.order_by(order))).scalars().all())


def _format_dirigeants(dirigeants: list[Dirigeant]) -> str:
    """Formate les dirigeants d'une entreprise pour une seule cellule CSV (FR-043).

    "Nom (Fonction)" par dirigeant, séparés par une virgule ; sans parenthèses si la
    fonction n'est pas renseignée.
    """
    return ", ".join(
        f"{d.nom} ({d.fonction})" if d.fonction else d.nom for d in dirigeants
    )


def build_entreprises_csv(
    entreprises: list[Entreprise], dirigeants_by_entreprise_id: dict[int, list[Dirigeant]]
) -> str:
    """Génère le CSV (délimiteur ";") des entreprises et de leurs dirigeants (FR-042, FR-043)."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(
        [
            "nom",
            "siren_siret",
            "adresse",
            "code_postal",
            "ville",
            "tranche_effectif",
            "code_naf",
            "activite",
            "telephone",
            "site_web",
            "created_at",
            "dirigeants",
        ]
    )
    for entreprise in entreprises:
        writer.writerow(
            [
                entreprise.nom,
                entreprise.siren_siret,
                entreprise.adresse or "",
                entreprise.code_postal or "",
                entreprise.ville or "",
                entreprise.tranche_effectif.value if entreprise.tranche_effectif else "",
                entreprise.code_naf or "",
                entreprise.activite or "",
                entreprise.telephone or "",
                entreprise.site_web or "",
                entreprise.created_at.isoformat(),
                _format_dirigeants(dirigeants_by_entreprise_id.get(entreprise.id, [])),
            ]
        )
    return output.getvalue()


async def delete_entreprise(db: AsyncSession, entreprise: Entreprise) -> None:
    """Supprime l'entreprise et ses données liées : dirigeants, notes, tâches rattachées,
    éléments de liste (FR-069) référençant l'entreprise ou l'un de ses dirigeants."""
    dirigeant_ids = list(
        (await db.execute(select(Dirigeant.id).where(Dirigeant.entreprise_id == entreprise.id)))
        .scalars()
        .all()
    )
    if dirigeant_ids:
        await db.execute(
            delete(Note).where(
                Note.cible_type == TargetType.DIRIGEANT, Note.cible_id.in_(dirigeant_ids)
            )
        )
        await db.execute(
            delete(ListeItem).where(
                ListeItem.cible_type == TargetType.DIRIGEANT, ListeItem.cible_id.in_(dirigeant_ids)
            )
        )
        await db.execute(delete(Dirigeant).where(Dirigeant.entreprise_id == entreprise.id))
    await db.execute(
        delete(Note).where(Note.cible_type == TargetType.ENTREPRISE, Note.cible_id == entreprise.id)
    )
    await db.execute(
        delete(ListeItem).where(
            ListeItem.cible_type == TargetType.ENTREPRISE, ListeItem.cible_id == entreprise.id
        )
    )
    await db.execute(
        update(Tache).where(Tache.entreprise_id == entreprise.id).values(entreprise_id=None)
    )
    await db.delete(entreprise)
    await db.commit()


async def update_entreprise(
    db: AsyncSession, entreprise: Entreprise, data: EntrepriseUpdate
) -> Entreprise:
    """Applique une modification partielle à une fiche entreprise (FR-006)."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entreprise, field, value)
    await db.commit()
    await db.refresh(entreprise)
    return entreprise


def _is_commissaire_aux_comptes(qualite: str | None) -> bool:
    """Un commissaire aux comptes (personne morale) n'a aucun lien de propriété réel
    avec l'entreprise — juste une obligation légale d'audit (FR-048)."""
    return bool(qualite) and "commissaire aux comptes" in qualite.lower()


def _personne_physique_to_dict(raw: dict, *, indirect: bool = False) -> dict:
    nom = " ".join(part for part in (raw.get("prenoms"), raw.get("nom")) if part)
    if indirect:
        nom = f"{nom}*"
    return {"nom": nom, "fonction": raw.get("qualite")}


async def _fetch_raw_dirigeants(siren_siret: str) -> list[dict]:
    """Un seul appel HTTP (sans réessai) à l'API tierce d'enrichissement (FR-008) —
    "Recherche d'entreprises" (recherche-entreprises.api.gouv.fr), service public
    gratuit, sans clé requise.

    Contrat réel : `GET {enrichment_api_url}?q=<siren_siret>` renvoie
    `{"results": [{"dirigeants": [...], ...}, ...]}` ; on prend le premier résultat.
    Chaque dirigeant brut est soit "personne physique" (`nom`, `prenoms`, `qualite`),
    soit "personne morale" (société dirigeante : holding, commissaire aux comptes... —
    `siren`, `denomination`, pas de `nom`/`prenoms`).
    """
    async with httpx.AsyncClient(timeout=settings.enrichment_api_timeout_seconds) as client:
        headers = {}
        if settings.enrichment_api_key:
            headers["Authorization"] = f"Bearer {settings.enrichment_api_key}"
        response = await client.get(
            settings.enrichment_api_url,
            params={"q": siren_siret},
            headers=headers,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        return results[0].get("dirigeants", []) if results else []


async def _resolve_personne_morale(morale_siren: str, qualite: str | None) -> list[dict]:
    """Tente de retrouver les personnes physiques derrière une personne morale
    dirigeante (holding, société mère... — FR-048, FR-049).

    Un seul niveau de récursion : si cette recherche ne renvoie que des personnes
    morales (ou aucun résultat), la branche est abandonnée sans erreur (EC-012). Les
    commissaires aux comptes sont exclus (aucun lien de propriété réel). Best-effort :
    toute erreur réseau sur ce sous-appel fait abandonner la branche plutôt que
    d'échouer tout l'enrichissement (contrairement à l'appel principal, cf.
    `refresh_dirigeants`).
    """
    if _is_commissaire_aux_comptes(qualite):
        return []
    try:
        sub_raw = await _fetch_raw_dirigeants(morale_siren)
    except (httpx.HTTPError, httpx.TimeoutException):
        logger.warning("Résolution de la personne morale %s échouée, abandon", morale_siren)
        return []
    return [
        _personne_physique_to_dict(d, indirect=True)
        for d in sub_raw
        if d.get("type_dirigeant") == "personne physique"
    ]


async def _call_enrichment_api(siren_siret: str) -> list[dict]:
    """Résout les dirigeants d'une entreprise via l'API tierce (FR-008), y compris
    indirectement via les personnes morales dirigeantes qui la contrôlent réellement
    (FR-048, FR-049). Seules les personnes physiques sont retenues au final : le
    modèle Dirigeant ne représente que des personnes.
    """
    raw_dirigeants = await _fetch_raw_dirigeants(siren_siret)

    resolved: list[dict] = []
    for d in raw_dirigeants:
        if d.get("type_dirigeant") == "personne physique":
            resolved.append(_personne_physique_to_dict(d))
        elif d.get("siren"):
            resolved.extend(await _resolve_personne_morale(d["siren"], d.get("qualite")))
    return resolved


async def refresh_dirigeants(db: AsyncSession, entreprise: Entreprise) -> list[Dirigeant]:
    """Récupère les dirigeants via l'API tierce, avec réessai automatique.

    FR-009, FR-010, FR-011. Inclut la résolution des personnes morales dirigeantes
    (FR-048, FR-049).
    """
    last_error: Exception | None = None
    for attempt in range(1, settings.enrichment_api_retry_attempts + 1):
        try:
            raw_dirigeants = await _call_enrichment_api(entreprise.siren_siret)
            break
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            last_error = exc
            logger.warning(
                "Enrichment API call failed attempt=%d/%d entreprise_id=%s",
                attempt,
                settings.enrichment_api_retry_attempts,
                entreprise.id,
            )
            if attempt < settings.enrichment_api_retry_attempts:
                await asyncio.sleep(2 ** (attempt - 1))
    else:
        logger.error(
            "Enrichment API failed after retries entreprise_id=%s",
            entreprise.id,
            exc_info=last_error,
        )
        raise EnrichmentApiError(
            "Impossible de récupérer les dirigeants, veuillez réessayer plus tard"
        )

    existing_names = {
        d.nom
        for d in (
            await db.execute(select(Dirigeant).where(Dirigeant.entreprise_id == entreprise.id))
        )
        .scalars()
        .all()
    }

    created: list[Dirigeant] = []
    for raw in raw_dirigeants:
        nom = (raw.get("nom") or "").strip()
        if not nom or nom in existing_names:
            continue
        dirigeant = Dirigeant(nom=nom, fonction=raw.get("fonction"), entreprise_id=entreprise.id)
        db.add(dirigeant)
        created.append(dirigeant)
        existing_names.add(nom)

    if created:
        await db.commit()
        for d in created:
            await db.refresh(d)
    return created
