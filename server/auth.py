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