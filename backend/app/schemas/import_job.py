from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.domain.enums.import_status import ImportStatus


class ImportRequest(BaseModel):
    mapping: dict[str, str]
    delimiter: str = ","

    model_config = ConfigDict(extra="forbid")

    @field_validator("delimiter")
    @classmethod
    def delimiter_must_be_one_char(cls, v: str) -> str:
        if len(v) != 1:
            raise ValueError("Le délimiteur doit être un seul caractère")
        return v


class ImportJobResponse(BaseModel):
    id: int
    status: ImportStatus
    total_rows: int
    success_count: int
    error_count: int
    created_at: datetime
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ImportRowErrorResponse(BaseModel):
    id: int
    row_number: int
    raw_data: dict
    reason: str

    model_config = ConfigDict(from_attributes=True)


class ModeleImportCreate(BaseModel):
    nom: str
    mapping_colonnes: dict[str, str]
    delimiteur: str = ","

    model_config = ConfigDict(extra="forbid")

    @field_validator("delimiteur")
    @classmethod
    def delimiteur_must_be_one_char(cls, v: str) -> str:
        if len(v) != 1:
            raise ValueError("Le délimiteur doit être un seul caractère")
        return v


class ModeleImportResponse(BaseModel):
    id: int
    nom: str
    mapping_colonnes: dict
    delimiteur: str

    model_config = ConfigDict(from_attributes=True)
