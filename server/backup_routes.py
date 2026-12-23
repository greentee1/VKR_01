from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from server.backup import create_database_backup
from server.database import get_db
from server.models import AuditLog, User
from server.permissions import require_backup_access

router = APIRouter(prefix="/backup", tags=["Резервное копирование"])


@router.post("/create")
def create_backup(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_backup_access),
):
    try:
        result = create_database_backup()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Не удалось создать резервную копию.") from exc

    try:
        db.add(AuditLog(
            user_id=current_user.id,
            action="backup_created",
            details=f"Создан дамп БД: {result['filename']}; размер={result['size_bytes']} байт",
        ))
        db.commit()
    except Exception:
        db.rollback()
    return result
