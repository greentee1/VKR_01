import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from server.auth import get_current_user
from server.database import get_db
from server.models import AuditLog, StoredFile, User
from security.crypto import encrypt_data, decrypt_data, calculate_sha256

router = APIRouter(prefix="/files", tags=["Файловое хранилище"])

PROJECT_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = (PROJECT_DIR / "storage" / "encrypted").resolve()
MAX_FILE_SIZE = 10 * 1024 * 1024


def _is_privileged(user: User) -> bool:
    return any(
        role.name in {"admin", "security_specialist"}
        for role in user.roles
    )


def _safe_storage_path(storage_name: str) -> Path:
    candidate = (STORAGE_DIR / storage_name).resolve()
    if candidate.parent != STORAGE_DIR:
        raise HTTPException(status_code=400, detail="Некорректный путь хранения.")
    return candidate


def _audit(db: Session, user: User, action: str, details: str) -> None:
    db.add(
        AuditLog(
            user_id=user.id,
            action=action,
            details=details,
        )
    )


@router.post("/upload")
async def upload_file(
    uploaded_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Не удалось зашифровать файл. Проверьте конфигурацию ключа.",
        )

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
        _audit(
            db, current_user, "file_uploaded",
            f"Загружен файл {original_name}; id записи будет назначен БД."
        )
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        storage_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Не удалось сохранить файл.")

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
    current_user: User = Depends(get_current_user),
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
    current_user: User = Depends(get_current_user),
):
    record = db.query(StoredFile).filter(StoredFile.id == file_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    if record.uploaded_by != current_user.id and not _is_privileged(current_user):
        raise HTTPException(status_code=403, detail="Нет доступа к этому файлу.")

    path = _safe_storage_path(record.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Файл отсутствует в хранилище.")

    try:
        plaintext = decrypt_data(path.read_bytes())
    except Exception:
        raise HTTPException(
            status_code=409,
            detail="Не удалось расшифровать файл: проверка защиты не пройдена.",
        )

    if calculate_sha256(plaintext) != record.sha256_hash:
        raise HTTPException(
            status_code=409,
            detail="Контрольная сумма файла не совпадает.",
        )

    safe_name = (
        record.filename.replace("\\", "_")
        .replace("/", "_").replace('"', "_")
        .replace("\r", "_").replace("\n", "_")
    )
    return Response(
        content=plaintext,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@router.delete("/{file_id}")
def delete_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.query(StoredFile).filter(StoredFile.id == file_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    if record.uploaded_by != current_user.id and not _is_privileged(current_user):
        raise HTTPException(status_code=403, detail="Нет прав на удаление файла.")

    path = _safe_storage_path(record.storage_path)
    try:
        db.delete(record)
        _audit(db, current_user, "file_deleted", f"Удалён файл {record.filename}.")
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Не удалось удалить запись файла.")

    # Удаляем физический файл после фиксации БД. При сбое может остаться
    # лишний зашифрованный файл; это безопаснее, чем потерять запись раньше файла.
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass

    return {"message": "Файл удалён.", "file_id": file_id}
