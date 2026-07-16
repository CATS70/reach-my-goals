from app.core.exceptions import ForbiddenError
from app.domain.enums.user_role import UserRole
from app.models.user import User


def check_owner_or_admin(owner_id: int, current_user: User) -> None:
    """Accès restreint au propriétaire de la ressource ou à l'Admin (FR-003, AC-002)."""
    if current_user.role != UserRole.ADMIN and owner_id != current_user.id:
        raise ForbiddenError()
