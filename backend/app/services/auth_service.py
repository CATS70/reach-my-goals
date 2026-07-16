import hashlib
from datetime import UTC, datetime, timedelta

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedError
from app.core.settings import settings
from app.domain.enums.target_type import TargetType
from app.models.user import User
from app.schemas.extension import ContextTokenClaims

pwd_context = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hashe un mot de passe en clair avec l'algorithme recommandé par pwdlib (Argon2)."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Vérifie un mot de passe en clair contre son hash stocké."""
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    """Génère un JWT d'accès de courte durée (FR-002)."""
    expire = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> str:
    """Génère un JWT de rafraîchissement de longue durée, destiné au cookie httpOnly."""
    expire = datetime.now(UTC) + timedelta(days=settings.jwt_refresh_days)
    payload = {"sub": str(user_id), "exp": expire, "type": "refresh"}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str = "access") -> int:
    """Décode un JWT et retourne l'id utilisateur (`sub`).

    Lève UnauthorizedError si le token est invalide, expiré, ou d'un type différent
    de `expected_type` ("access" ou "refresh").
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != expected_type:
            raise InvalidTokenError("Invalid token type")
        return int(payload["sub"])
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired token") from exc


def create_context_token(user_id: int, target_type: TargetType, target_id: int, nom: str) -> str:
    """Génère le JWT de contexte de l'extension Chrome (FR-052).

    Privilège minimal (NFR-006) : ne sert qu'à autoriser une seule action (attacher du
    contenu à la fiche `target_type`/`target_id` désignée), pas d'accès général à l'API
    contrairement au JWT d'accès de session.
    """
    expire = datetime.now(UTC) + timedelta(hours=settings.extension_context_token_expire_hours)
    payload = {
        "sub": str(user_id),
        "target_type": target_type.value,
        "target_id": target_id,
        "nom": nom,
        "exp": expire,
        "type": "extension_context",
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_context_token(token: str) -> ContextTokenClaims:
    """Décode un JWT de contexte (FR-055).

    Lève UnauthorizedError si le token est invalide, expiré, ou n'est pas un JWT de
    contexte (ex. un JWT d'accès de session utilisé à la mauvaise place).
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != "extension_context":
            raise InvalidTokenError("Invalid token type")
        return ContextTokenClaims(
            user_id=int(payload["sub"]),
            target_type=TargetType(payload["target_type"]),
            target_id=payload["target_id"],
            nom=payload["nom"],
        )
    except (InvalidTokenError, KeyError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired context token") from exc


async def email_exists(db: AsyncSession, email: str) -> bool:
    """Indique si un compte utilisateur existe déjà pour cet email."""
    result = await db.scalar(select(User.id).where(User.email == email))
    return result is not None


async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
    """Vérifie email/mot de passe (FR-002). Retourne None si invalide ou compte inactif."""
    user = await db.scalar(select(User).where(User.email == email))
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        return None
    return user


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def save_refresh_token(db: AsyncSession, user_id: int, token: str) -> None:
    """Enregistre le hash du refresh token courant, remplaçant le précédent."""
    await db.execute(
        update(User).where(User.id == user_id).values(refresh_token_hash=_hash_token(token))
    )
    await db.commit()


async def invalidate_refresh_token(db: AsyncSession, user_id: int) -> None:
    """Efface le refresh token de l'utilisateur (déconnexion)."""
    await db.execute(update(User).where(User.id == user_id).values(refresh_token_hash=None))
    await db.commit()


async def verify_refresh_token_valid(db: AsyncSession, user_id: int, token: str) -> bool:
    """Compare le refresh token fourni au hash enregistré pour cet utilisateur."""
    user = await db.get(User, user_id)
    if not user or not user.refresh_token_hash:
        return False
    return user.refresh_token_hash == _hash_token(token)
