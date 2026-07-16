from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums.target_type import TargetType

_ALLOWED_URL_SCHEMES = ("http://", "https://")


class ContextTokenRequest(BaseModel):
    """Demande de JWT de contexte pour une fiche (FR-050, FR-051), avant transmission à
    l'extension et ouverture de l'onglet externe."""

    target_type: TargetType
    target_id: int

    model_config = ConfigDict(extra="forbid")


class ContextTokenResponse(BaseModel):
    """JWT de contexte signé, à transmettre à l'extension (FR-052, FR-053)."""

    token: str


class ContextTokenClaims(BaseModel):
    """Contenu décodé d'un JWT de contexte valide (FR-052) — pas un schéma de requête/
    réponse HTTP, utilisé en interne comme résultat de la dépendance `ContextToken`."""

    user_id: int
    target_type: TargetType
    target_id: int
    nom: str


class ExtensionContentRequest(BaseModel):
    """Contenu texte + URL source envoyés par l'extension Chrome (FR-054)."""

    contenu: str = Field(min_length=1)
    url_source: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("url_source")
    @classmethod
    def validate_url_source(cls, v: str) -> str:
        """Rejette tout schéma autre que http(s) (ex. "javascript:") : url_source est
        affiché tel quel comme href par le frontend (NotesList.tsx)."""
        if not v.lower().startswith(_ALLOWED_URL_SCHEMES):
            raise ValueError("url_source doit être une URL http:// ou https://")
        return v
