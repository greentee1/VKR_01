from fastapi import Depends, HTTPException, status

from server.auth import get_current_user
from server.models import User

def require_roles(*allowed_roles):
    def role_checker(
            user: User = Depends(get_current_user)
    ):
        user_roles = {role.name for role in user.roles}

        if not user_roles.intersection(allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения операции"
)

        return user

    return role_checker
        
        