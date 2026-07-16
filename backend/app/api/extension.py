from fastapi import APIRouter

from app.api.deps import DB, ContextToken, CurrentUser
from app.schemas.extension import ContextTokenRequest, ContextTokenResponse, ExtensionContentRequest
from app.schemas.note import NoteResponse
from app.services import extension_service

router = APIRouter(prefix="/extension", tags=["extension"])


@router.post("/context-token", response_model=ContextTokenResponse)
async def create_context_token(
    data: ContextTokenRequest, db: DB, current_user: CurrentUser
) -> ContextTokenResponse:
    """Génère le JWT de contexte pour une fiche, avant transmission à l'extension et
    ouverture de l'onglet externe (FR-050 à FR-052).
    """
    token = await extension_service.create_context_token_for_target(
        db, current_user, data.target_type, data.target_id
    )
    return ContextTokenResponse(token=token)


@router.post(
    "/content",
    response_model=NoteResponse,
    status_code=201,
    responses={
        401: {"description": "Invalid or expired context token"},
        404: {"description": "Fiche cible introuvable"},
    },
)
async def receive_content(
    data: ExtensionContentRequest, db: DB, claims: ContextToken
) -> NoteResponse:
    """Reçoit le contenu envoyé par l'extension Chrome, authentifié par le JWT de
    contexte seul (FR-054, FR-055).
    """
    return await extension_service.receive_extension_content(
        db, claims, data.contenu, data.url_source
    )
