from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import AuditLog, Role, User
from server.permissions import require_roles
from server.schemas import UserCreate, UserRoleUpdate, UserStatusUpdate
from security.password import hash_password


router = APIRouter(prefix="/users", tags=["Управление пользователями"])


def write_audit(
    db: Session,
    user_id: int | None,
    action: str,
    details: str,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            details=details,
        )
    )


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "is_active": user.is_active,
        "roles": [role.name for role in user.roles],
        "created_at": user.created_at,
    }


@router.get("/")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "security_specialist")
    ),
):
    users = db.query(User).order_by(User.id).all()
    return [serialize_user(user) for user in users]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким логином уже существует",
        )

    role = db.query(Role).filter(Role.name == data.role).first()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Указанная роль не существует",
        )

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        email=data.email,
        is_active=True,
        roles=[role],
    )

    try:
        db.add(user)
        db.flush()
        write_audit(
            db,
            current_user.id,
            "user_created",
            f"Создан пользователь id={user.id}, username={user.username}, role={role.name}",
        )
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Не удалось создать пользователя: проверьте уникальность логина",
        )

    return serialize_user(user)


@router.put("/{user_id}/role")
def update_user_role(
    user_id: int,
    data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.id == current_user.id and data.role != "admin":
        raise HTTPException(
            status_code=400,
            detail="Нельзя снять собственную роль администратора",
        )

    role = db.query(Role).filter(Role.name == data.role).first()
    if role is None:
        raise HTTPException(status_code=400, detail="Указанная роль не существует")

    old_roles = [item.name for item in user.roles]
    user.roles = [role]
    write_audit(
        db,
        current_user.id,
        "user_role_updated",
        f"Пользователь id={user.id}: роли {old_roles} заменены на {data.role}",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.patch("/{user_id}/status")
def update_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    if user.id == current_user.id and not data.is_active:
        raise HTTPException(
            status_code=400,
            detail="Нельзя деактивировать собственную учётную запись",
        )

    old_status = user.is_active
    user.is_active = data.is_active
    write_audit(
        db,
        current_user.id,
        "user_status_updated",
        f"Пользователь id={user.id}: is_active {old_status} -> {data.is_active}",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)
