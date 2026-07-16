from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums.note_origine import NoteOrigine
from app.domain.enums.target_type import TargetType
from app.models.note import Note
from app.models.user import User
from app.schemas.extension import ContextTokenClaims
from app.services import dirigeant_service, entreprise_service
from app.services.auth_service import create_context_token
from app.services.note_service import create_note


async def _get_target_nom(
    db: AsyncSession, target_type: TargetType, target_id: int, current_user: User
) -> str:
    """Vérifie que la fiche existe et que l'utilisateur y a accès, retourne son nom.

    Lève NotFoundError si la fiche n'existe pas, ForbiddenError si l'utilisateur n'y a
    pas accès (FR-003) — appelé au moment de la génération du token, pas à la réception
    du contenu (FR-050 à FR-052).
    """
    if target_type == TargetType.ENTREPRISE:
        entreprise = await entreprise_service.get_entreprise_or_404(db, target_id)
        entreprise_service.check_ownership(entreprise, current_user)
        return entreprise.nom

    dirigeant = await dirigeant_service.get_dirigeant_or_404(db, target_id)
    entreprise = await entreprise_service.get_entreprise_or_404(db, dirigeant.entreprise_id)
    entreprise_service.check_ownership(entreprise, current_user)
    return dirigeant.nom


async def create_context_token_for_target(
    db: AsyncSession, current_user: User, target_type: TargetType, target_id: int
) -> str:
    """Génère le JWT de contexte pour une fiche entreprise ou dirigeant (FR-050 à FR-052).

    La propriété de la fiche est vérifiée ici (FR-003), pas à la réception du contenu
    (`receive_extension_content`), qui n'authentifie plus que via ce token seul
    (privilège minimal, NFR-006).
    """
    nom = await _get_target_nom(db, target_type, target_id, current_user)
    return create_context_token(current_user.id, target_type, target_id, nom)


async def receive_extension_content(
    db: AsyncSession, claims: ContextTokenClaims, contenu: str, url_source: str
) -> Note:
    """Reçoit le contenu envoyé par l'extension Chrome (FR-054).

    Authentifié par le JWT de contexte seul (`claims`), pas par une session utilisateur
    classique. Rejette (404, sans rien créer) si la fiche désignée par le token a été
    supprimée depuis sa génération (FR-055, EC-013).
    """
    if claims.target_type == TargetType.ENTREPRISE:
        await entreprise_service.get_entreprise_or_404(db, claims.target_id)
    else:
        await dirigeant_service.get_dirigeant_or_404(db, claims.target_id)

    return await create_note(
        db,
        target_type=claims.target_type,
        target_id=claims.target_id,
        contenu=contenu,
        created_by_id=claims.user_id,
        origine=NoteOrigine.EXTENSION,
        url_source=url_source,
    )
