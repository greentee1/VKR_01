"""API защищённого файлового хранилища КСЗИ «Университет»."""

import uuid
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from server.auth import get_current_user
from server.database import get_db
from server.models import AuditLog, StoredFile, User
from server.permissions import require_document_access
from security.crypto import encrypt_data, decrypt_data, calculate_sha256

router = APIRouter(prefix="/files", tags=["Файловое хранилище"])

PROJECT_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = (PROJECT_DIR / "storage" / "encrypted").resolve()
MAX_FILE_SIZE = 10 * 1024 * 1024
PRIVILEGED_ROLES = {"admin", "security_specialist"}


def _is_privileged(user: User) -> bool:
    return any(role.name in PRIVILEGED_ROLES for role in user.roles)


def _safe_storage_path(storage_name: str) -> Path:
    # В БД хранится только системное имя файла, а не произвольный путь.
    if not storage_name or Path(storage_name).name != storage_name:
        raise HTTPException(status_code=400, detail="Некорректный путь хранения.")
    candidate = (STORAGE_DIR / storage_name).resolve()
    if candidate.parent != STORAGE_DIR:
        raise HTTPException(status_code=400, detail="Некорректный путь хранения.")
    return candidate


def _audit(db: Session, user: User, action: str, details: str) -> None:
    db.add(AuditLog(user_id=user.id, action=action, details=details))


def _deny(db: Session, user: User, action: str, details: str):
    try:
        _audit(db, user, action, details)
        db.commit()
    except Exception:
        db.rollback()
    raise HTTPException(status_code=403, detail="Недостаточно прав для этой операции.")


@router.post("/upload")
async def upload_file(
    uploaded_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_document_access),
):
    original_name = Path(uploaded_file.filename or "document").name
    if original_name in {"", ".", ".."}:
        raise HTTPException(status_code=400, detail="Некорректное имя файла.")

    data = await uploaded_file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Размер файла превышает 10 МБ.")
    if not data:
        raise HTTPException(status_code=400, detail="Пустые файлы не допускаются.")

    try:
        encrypted = encrypt_data(data)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Не удалось зашифровать файл. Проверьте FILE_ENCRYPTION_KEY.",
        ) from exc

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    storage_name = f"{uuid.uuid4().hex}.enc"
    storage_path = _safe_storage_path(storage_name)

    try:
        storage_path.write_bytes(encrypted)
        record = StoredFile(
            filename=original_name,
            storage_path=storage_name,
            sha256_hash=calculate_sha256(data),
            file_size=len(data),
            uploaded_by=current_user.id,
        )
        db.add(record)
        _audit(db, current_user, "file_uploaded", f"Загружен документ: {original_name}.")
        db.commit()
        db.refresh(record)
    except Exception as exc:
        db.rollback()
        storage_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Не удалось сохранить файл.") from exc

    return {
        "id": record.id,
        "filename": record.filename,
        "size": record.file_size,
        "sha256": record.sha256_hash,
        "encrypted": True,
    }


@router.get("/")
def list_files(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_document_access),
):
    query = db.query(StoredFile)
    if not _is_privileged(current_user):
        query = query.filter(StoredFile.uploaded_by == current_user.id)
    records = query.order_by(StoredFile.created_at.desc()).all()
    return [
        {
            "id": item.id,
            "filename": item.filename,
            "size": item.file_size,
            "uploaded_by": item.uploaded_by,
            "created_at": item.created_at,
        }
        for item in records
    ]


@router.get("/{file_id}/download")
def download_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_document_access),
):
    record = db.query(StoredFile).filter(StoredFile.id == file_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    if record.uploaded_by != current_user.id and not _is_privileged(current_user):
        _deny(
            db, current_user, "file_access_denied",
            f"Отказ в скачивании документа id={file_id}.",
        )

    path = _safe_storage_path(record.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Файл отсутствует в хранилище.")

    try:
        plaintext = decrypt_data(path.read_bytes())
    except Exception as exc:
        try:
            _audit(db, current_user, "file_decryption_failed", f"Ошибка расшифрования документа id={file_id}.")
            db.commit()
        except Exception:
            db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось расшифровать файл: файл повреждён или ключ не соответствует.",
        ) from exc

    if calculate_sha256(plaintext) != record.sha256_hash:
        try:
            _audit(db, current_user, "file_integrity_failed", f"SHA-256 не совпадает для документа id={file_id}.")
            db.commit()
        except Exception:
            db.rollback()
        raise HTTPException(status_code=409, detail="Контрольная сумма файла не совпадает.")

    try:
        _audit(db, current_user, "file_downloaded", f"Скачан документ id={file_id}.")
        db.commit()
    except Exception:
        db.rollback()

    safe_name = (
        record.filename.replace("\\", "_").replace("/", "_")
        .replace('"', "_").replace("\r", "_").replace("\n", "_")
    )
    return Response(
        content=plaintext,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition":
                f'attachment; filename="document"; filename*=UTF-8\'\'{quote(safe_name)}'
        },
    )


@router.delete("/{file_id}")
def delete_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_document_access),
):
    record = db.query(StoredFile).filter(StoredFile.id == file_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    if record.uploaded_by != current_user.id and not _is_privileged(current_user):
        _deny(
            db, current_user, "file_delete_denied",
            f"Отказ в удалении документа id={file_id}.",
        )

    path = _safe_storage_path(record.storage_path)
    try:
        db.delete(record)
        _audit(db, current_user, "file_deleted", f"Удалён документ id={file_id}, имя={record.filename}.")
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Не удалось удалить запись файла.") from exc

    # Физическое удаление после commit: возможный остаток — зашифрованный orphan-файл.
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
    return {"message": "Файл удалён.", "file_id": file_id}


@router.post("/{file_id}/verify")
def verify_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_document_access),
):
    record = db.query(StoredFile).filter(StoredFile.id == file_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    if record.uploaded_by != current_user.id and not _is_privileged(current_user):
        _deny(
            db, current_user, "file_verify_denied",
            f"Отказ в проверке целостности документа id={file_id}.",
        )

    path = _safe_storage_path(record.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Файл отсутствует в хранилище.")

    try:
        plaintext = decrypt_data(path.read_bytes())
    except Exception as exc:
        try:
            _audit(db, current_user, "file_decryption_failed",
                   f"Ошибка расшифрования при проверке документа id={file_id}.")
            db.commit()
        except Exception:
            db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось расшифровать файл: файл повреждён или ключ не соответствует.",
        ) from exc

    actual = calculate_sha256(plaintext)
    matches = actual == record.sha256_hash
    try:
        _audit(
            db, current_user,
            "file_integrity_checked" if matches else "file_integrity_failed",
            f"Проверка целостности документа id={file_id}: "
            f"{'OK' if matches else 'SHA-256 не совпадает'}.",
        )
        db.commit()
    except Exception:
        db.rollback()

    return {
        "id": record.id,
        "filename": record.filename,
        "expected_sha256": record.sha256_hash,
        "actual_sha256": actual,
        "matches": matches,
        "size": len(plaintext),
    }