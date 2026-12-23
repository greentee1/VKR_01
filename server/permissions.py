from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from server.auth import get_current_user
from server.database import get_db
from server.models import AuditLog, User

ADMIN = "admin"
SECURITY_SPECIALIST = "security_specialist"
EMPLOYEE = "employee"


def require_roles(*allowed_roles: str):
    """Разрешает запрос, если у пользователя есть хотя бы одна разрешённая роль."""
    allowed = set(allowed_roles)

    def role_checker(
        request: Request,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
    ) -> User:
        user_roles = {role.name for role in user.roles}
        if not user_roles.intersection(allowed):
            try:
                db.add(AuditLog(
                    user_id=user.id,
                    action="access_denied",
                    details=(
                        f"{request.method} {request.url.path}; "
                        f"allowed_roles={','.join(sorted(allowed))}"
                    ),
                ))
                db.commit()
            except Exception:
                db.rollback()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения операции",
            )
        return user

    return role_checker


require_admin = require_roles(ADMIN)
require_security_specialist = require_roles(SECURITY_SPECIALIST)
require_document_access = require_roles(ADMIN, SECURITY_SPECIALIST, EMPLOYEE)
require_backup_access = require_roles(ADMIN, SECURITY_SPECIALIST)
