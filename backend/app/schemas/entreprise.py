import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums.tranche_effectif import TrancheEffectif

_NAF_PATTERN = re.compile(r"^\d{2}\.\d{2}[A-Z]$")


def _validate_siren_siret(value: str) -> str:
    if not value.isdigit() or len(value) not in (9, 14):
        raise ValueError("Le SIREN doit comporter 9 chiffres ou le SIRET 14 chiffres")
    return value


def _validate_code_naf(value: str) -> str:
    if not _NAF_PATTERN.match(value):
        raise ValueError("Le code NAF doit respecter le format 00.00X (ex. 43.22A)")
    return value


class EntrepriseCreate(BaseModel):
    nom: str = Field(min_length=1, max_length=200)
    siren_siret: str
    adresse: str | None = Field(None, max_length=255)
    code_postal: str | None = Field(None, max_length=5)
    ville: str | None = Field(None, max_length=100)
    tranche_effectif: TrancheEffectif | None = None
    code_naf: str | None = Field(None, max_length=6)
    activite: str | None = Field(None, max_length=200)
    telephone: str | None = Field(None, max_length=20)
    site_web: str | None = Field(None, max_length=255)

    model_config = ConfigDict(extra="forbid")

    @field_validator("siren_siret")
    @classmethod
    def validate_siren_siret(cls, v: str) -> str:
        return _validate_siren_siret(v)

    @field_validator("code_naf")
    @classmethod
    def validate_code_naf(cls, v: str | None) -> str | None:
        return _validate_code_naf(v) if v is not None else v


class EntrepriseUpdate(BaseModel):
    nom: str | None = Field(None, min_length=1, max_length=200)
    siren_siret: str | None = None
    adresse: str | None = Field(None, max_length=255)
    code_postal: str | None = Field(None, max_length=5)
    ville: str | None = Field(None, max_length=100)
    tranche_effectif: TrancheEffectif | None = None
    code_naf: str | None = Field(None, max_length=6)
    activite: str | None = Field(None, max_length=200)
    telephone: str | None = Field(None, max_length=20)
    site_web: str | None = Field(None, max_length=255)

    model_config = ConfigDict(extra="forbid")

    @field_validator("siren_siret")
    @classmethod
    def validate_siren_siret(cls, v: str | None) -> str | None:
        return _validate_siren_siret(v) if v is not None else v

    @field_validator("code_naf")
    @classmethod
    def validate_code_naf(cls, v: str | None) -> str | None:
        return _validate_code_naf(v) if v is not None else v


class EntrepriseFilters(BaseModel):
    """Filtres par colonne pour la liste des entreprises (FR-037).

    `tranche_effectif_vide`/`activite_vide` filtrent sur une valeur absente (FR-039,
    utilisé par le drill-down du tableau de bord entreprises) ; prioritaires sur la
    valeur de leur champ respectif si les deux sont fournis.
    """

    siren_siret: str | None = None
    ville: str | None = None
    tranche_effectif: TrancheEffectif | None = None
    activite: str | None = None
    code_naf: str | None = None
    created_at: str | None = None
    tranche_effectif_vide: bool = False
    activite_vide: bool = False


class EntrepriseResponse(BaseModel):
    id: int
    nom: str
    siren_siret: str
    adresse: str | None
    code_postal: str | None
    ville: str | None
    tranche_effectif: TrancheEffectif | None
    code_naf: str | None
    activite: str | None
    telephone: str | None
    site_web: str | None
    owner_id: int

    model_config = ConfigDict(from_attributes=True)
