from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import AuditLog, User
from server.permissions import require_backup_access, require_admin
from server.storage_backup import (
    STORAGE_BACKUP_DIR, create_storage_backup, restore_storage_backup,
    verify_storage_backup,
)

router = APIRouter(prefix="/storage-backup", tags=["Резервирование файлов"])


def _audit(db: Session, user: User, action: str, details: str) -> None:
    try:
        db.add(AuditLog(user_id=user.id, action=action, details=details))
        db.commit()
    except Exception:
        db.rollback()


@router.post("/create")
def create_backup(
    db: Session = Depends(get_db),
    user: User = Depends(require_backup_access),
):
    try:
        result = create_storage_backup()
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Не удалось создать архив файлов.") from exc
    _audit(db, user, "storage_backup_created", f"{result['filename']}; файлов={result['file_count']}")
    return result


@router.get("/list")
def list_backups(user: User = Depends(require_backup_access)):
    STORAGE_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return [
        {"filename": p.name, "size_bytes": p.stat().st_size, "modified_at": p.stat().st_mtime}
        for p in sorted(STORAGE_BACKUP_DIR.glob("kszi_storage_*.zip"),
                        key=lambda x: x.stat().st_mtime, reverse=True)
        if p.is_file() and not p.is_symlink()
    ]


@router.post("/verify/{filename}")
def verify_backup(filename: str, user: User = Depends(require_backup_access)):
    try:
        return verify_storage_backup(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/restore/{filename}")
def restore_backup(
    filename: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    try:
        result = restore_storage_backup(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Не удалось восстановить архив файлов.") from exc
    _audit(db, user, "storage_backup_restored", f"{filename}; восстановлено={result['restored_files']}")
    return result
