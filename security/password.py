from argon2 import PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError,
)

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Создаёт хеш пароля с использованием Argon2id."""
    if not password:
        raise ValueError("Пароль не должен быть пустым.")
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль относительно сохранённого хеша."""
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
