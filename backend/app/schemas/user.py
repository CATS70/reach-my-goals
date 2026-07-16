from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums.user_role import UserRole


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8)
    role: UserRole = UserRole.USER

    model_config = ConfigDict(extra="forbid")


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    role: UserRole
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TransferOwnershipRequest(BaseModel):
    """Transfert de propriété d'entités d'un utilisateur vers un autre (FR-005)."""

    target_user_id: int
    entreprise_ids: list[int] = []
    tache_ids: list[int] = []
    objectif_ids: list[int] = []

    model_config = ConfigDict(extra="forbid")
