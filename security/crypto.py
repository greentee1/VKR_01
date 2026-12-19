"""Шифрование файлов AES-256-GCM и контрольная сумма SHA-256."""

import base64
import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AAD = b"kszi-university-file-v1"
NONCE_SIZE = 12
TAG_SIZE = 16


def get_encryption_key() -> bytes:
    value = os.getenv("FILE_ENCRYPTION_KEY")
    if not value:
        raise RuntimeError(
            "Не задан FILE_ENCRYPTION_KEY в .env. "
            "Создайте ключ и сохраните его отдельно."
        )
    try:
        key = base64.b64decode(value, validate=True)
    except Exception as exc:
        raise RuntimeError(
            "FILE_ENCRYPTION_KEY должен быть корректным Base64."
        ) from exc
    if len(key) != 32:
        raise RuntimeError(
            "FILE_ENCRYPTION_KEY после декодирования должен содержать 32 байта."
        )
    return key


def encrypt_data(data: bytes) -> bytes:
    if not isinstance(data, bytes):
        raise TypeError("Для шифрования ожидаются данные типа bytes.")
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(get_encryption_key()).encrypt(nonce, data, AAD)
    return nonce + ciphertext


def decrypt_data(encrypted_data: bytes) -> bytes:
    if len(encrypted_data) < NONCE_SIZE + TAG_SIZE:
        raise ValueError("Зашифрованный файл имеет некорректный формат.")
    nonce = encrypted_data[:NONCE_SIZE]
    ciphertext = encrypted_data[NONCE_SIZE:]
    try:
        return AESGCM(get_encryption_key()).decrypt(
            nonce, ciphertext, AAD
        )
    except InvalidTag as exc:
        raise ValueError(
            "Проверка подлинности AES-GCM не пройдена: "
            "файл повреждён или ключ не соответствует."
        ) from exc


def calculate_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
