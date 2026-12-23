import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import User, LoginAttempt
from server.schemas import LoginRequest, TokenResponse, UserResponse
from security.password import verify_password

load_dotenv()

router = APIRouter(prefix="/auth", tags=["Авторизация"])

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET должен быть задан в .env и содержать не менее 32 символов."
    )

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30
bearer_scheme = HTTPBearer()


def create_access_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": str(user.id),
        "exp": expires,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()

    success = (
        user is not None
        and user.is_active
        and verify_password(data.password, user.password_hash)
    )

    db.add(LoginAttempt(username=data.username, successful=bool(success)))
    db.commit()

    if not success:
        raise HTTPException(
            status_code=401,
            detail="Неверный логин или пароль",
        )

    return TokenResponse(access_token=create_access_token(user))


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Недействительный токен")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Учётная запись недоступна",
        )
    return user


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_user)):
    return UserResponse(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        roles=[role.name for role in user.roles],
    )
