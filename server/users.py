from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import User, Role, AuditLog
from server.auth import get_current_user
from server.permissions import require_roles
from server.schemas import (
    UserCreate,
    UserRoleUpdate,
    UserStatusUpdate,
    UserAdminResponse,
)
from security.password import hash_password


router = APIRouter(prefix="/users", tags=["Пользователи"])


def write_audit(
    db: Session,
    actor_id: int,
    action: str,
    details: str
):
    db.add(AuditLog(
        user_id=actor_id,
        action=action,
        details=details
    ))


def serialize_user(user: User):
    return UserAdminResponse(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        roles=[role.name for role in user.roles]
    )


@router.get(
    "/",
    response_model=list[UserAdminResponse]
)
def list_users(
    db: Session = Depends(get_db),
    actor: User = Depends(
        require_roles("admin", "security_specialist")
    )
):
    users = db.query(User).order_by(User.id).all()
    return [serialize_user(user) for user in users]


@router.post(
    "/",
    response_model=UserAdminResponse,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin"))
):
    if db.query(User).filter(
        User.username == data.username
    ).first():
        raise HTTPException(
            status_code=409,
            detail="Пользователь с таким логином уже существует"
        )

    role = db.query(Role).filter(
        Role.name == data.role
    ).first()

    if role is None:
        raise HTTPException(
            status_code=400,
            detail="Указанная роль не существует"
        )

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        email=data.email,
        is_active=True,
        roles=[role]
    )

    try:
        db.add(user)
        db.flush()

        write_audit(
            db,
            actor.id,
            "USER_CREATED",
            f"Создан пользователь {user.username}; роль: {role.name}"
        )

        db.commit()
        db.refresh(user)
        return serialize_user(user)

    except Exception:
        db.rollback()
        raise


@router.put(
    "/{user_id}/role",
    response_model=UserAdminResponse
)
def change_user_role(
    user_id: int,
    data: UserRoleUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin"))
):
    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.id == actor.id and data.role != "admin":
        raise HTTPException(
            status_code=400,
            detail="Нельзя снять собственную роль администратора"
        )

    role = db.query(Role).filter(Role.name == data.role).first()

    if role is None:
        raise HTTPException(status_code=400, detail="Роль не найдена")

    old_roles = ", ".join(item.name for item in user.roles)
    user.roles = [role]

    write_audit(
        db,
        actor.id,
        "USER_ROLE_CHANGED",
        f"Пользователь {user.username}: {old_roles} -> {role.name}"
    )

    db.commit()
    db.refresh(user)

    return serialize_user(user)


@router.patch(
    "/{user_id}/status",
    response_model=UserAdminResponse
)
def change_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin"))
):
    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.id == actor.id and not data.is_active:
        raise HTTPException(
            status_code=400,
            detail="Нельзя деактивировать собственную учётную запись"
        )

    user.is_active = data.is_active

    write_audit(
        db,
        actor.id,
        "USER_STATUS_CHANGED",
        f"Пользователь {user.username}; активен: {data.is_active}"
    )

    db.commit()
    db.refresh(user)

    return serialize_user(user)