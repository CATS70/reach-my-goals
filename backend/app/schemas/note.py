from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.note_origine import NoteOrigine
from app.domain.enums.target_type import TargetType


class NoteCreate(BaseModel):
    contenu: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")


class NoteUpdate(BaseModel):
    contenu: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")


class NoteResponse(BaseModel):
    id: int
    contenu: str
    cible_type: TargetType
    cible_id: int
    origine: NoteOrigine
    url_source: str | None
    created_by_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
