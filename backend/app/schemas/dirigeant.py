from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DirigeantCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=150)
    fonction: str | None = Field(None, max_length=100)
    telephone: str | None = Field(None, max_length=20)
    email: EmailStr | None = None

    model_config = ConfigDict(extra="forbid")


class DirigeantUpdate(BaseModel):
    nom: str | None = Field(None, min_length=1, max_length=150)
    fonction: str | None = Field(None, max_length=100)
    telephone: str | None = Field(None, max_length=20)
    email: EmailStr | None = None

    model_config = ConfigDict(extra="forbid")


class DirigeantResponse(BaseModel):
    id: int
    nom: str
    fonction: str | None
    telephone: str | None
    email: str | None
    entreprise_id: int

    model_config = ConfigDict(from_attributes=True)


class DirigeantFilters(BaseModel):
    """Filtres par colonne pour la vue liste des dirigeants (FR-060)."""

    nom: str | None = None
    fonction: str | None = None
    entreprise: str | None = None
    telephone: str | None = None
    email: str | None = None


class DirigeantListItem(DirigeantResponse):
    """Élément de la vue liste des dirigeants (FR-059) : ajoute le nom de l'entreprise
    rattachée, absent de DirigeantResponse (contrat inchangé pour la fiche dirigeant)."""

    entreprise_nom: str

    model_config = ConfigDict(from_attributes=True)
