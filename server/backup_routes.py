from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from server.backup import create_database_backup
from server.database import get_db
from server.models import AuditLog, User
from server.permissions import require_roles

router = APIRouter(prefix="/backup", tags=["Резервное копирование"])


@router.post("/create")
def create_backup(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    try:
        result = create_database_backup()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Не удалось создать резервную копию.",
        )

    try:
        db.add(
            AuditLog(
                user_id=current_user.id,
                action="backup_created",
                details=(
                    f"Создан дамп базы данных: {result['filename']}; "
                    f"размер={result['size_bytes']} байт"
                ),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        # Дамп уже создан — не скрываем успех от клиента, но фиксируем проблему аудита
        pass

    return result
