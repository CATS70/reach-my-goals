from fastapi import APIRouter, Request, Response

from app.api.deps import DB, CurrentUser
from app.core.exceptions import UnauthorizedError
from app.core.limiter import limiter
from app.core.settings import settings
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.jwt_refresh_days * 24 * 60 * 60,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={401: {"description": "Invalid credentials"}},
)
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest, response: Response, db: DB) -> TokenResponse:
    """Authentifie par email/mot de passe (FR-002).

    Retourne un access token et pose le refresh token en cookie.
    """
    user = await auth_service.authenticate(db, data.email, data.password)
    if not user:
        raise UnauthorizedError("Invalid credentials")

    refresh_token = auth_service.create_refresh_token(user.id)
    await auth_service.save_refresh_token(db, user.id, refresh_token)
    _set_refresh_cookie(response, refresh_token)

    return TokenResponse(access_token=auth_service.create_access_token(user.id))


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={401: {"description": "Invalid or expired refresh token"}},
)
async def refresh(request: Request, response: Response, db: DB) -> TokenResponse:
    """Renouvelle l'access token depuis le refresh token httpOnly."""
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedError("Missing refresh token")

    user_id = auth_service.decode_token(refresh_token, expected_type="refresh")
    if not await auth_service.verify_refresh_token_valid(db, user_id, refresh_token):
        raise UnauthorizedError("Invalid or expired refresh token")

    new_refresh_token = auth_service.create_refresh_token(user_id)
    await auth_service.save_refresh_token(db, user_id, new_refresh_token)
    _set_refresh_cookie(response, new_refresh_token)

    return TokenResponse(access_token=auth_service.create_access_token(user_id))


@router.post("/logout", status_code=204)
async def logout(response: Response, current_user: CurrentUser, db: DB) -> None:
    """Invalide le refresh token courant."""
    await auth_service.invalidate_refresh_token(db, current_user.id)
    response.delete_cookie("refresh_token")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: CurrentUser) -> UserResponse:
    """Retourne l'utilisateur connecté (nom, rôle) pour l'affichage du header/sidebar."""
    return current_user
