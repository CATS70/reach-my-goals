from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.db import get_db
from app.domain.enums.user_role import UserRole
from app.models.user import User
from app.schemas.extension import ContextTokenClaims
from app.services.auth_service import decode_context_token, decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

DB = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DB,
) -> User:
    user_id = decode_token(token, expected_type="access")
    user = await db.get(User, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: UserRole):
    async def check(current_user: CurrentUser) -> User:
        if current_user.role not in roles:
            raise ForbiddenError()
        return current_user

    return check


AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]


async def get_context_token_claims(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> ContextTokenClaims:
    """Décode le JWT de contexte de l'extension Chrome (FR-052, FR-055).

    Authentifie et autorise `POST /extension/content` à lui seul — aucun autre JWT de
    session n'est nécessaire (privilège minimal, NFR-006).
    """
    return decode_context_token(token)


ContextToken = Annotated[ContextTokenClaims, Depends(get_context_token_claims)]
