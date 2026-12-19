from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import AuditLog, User
from server.permissions import require_roles

router = APIRouter(prefix="/audit", tags=["Журнал аудита"])


@router.get("/")
def list_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "security_specialist")
    ),
):
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(500)
        .all()
    )
    return [
        {
            "id": item.id,
            "user_id": item.user_id,
            "action": item.action,
            "details": item.details,
            "created_at": item.created_at,
        }
        for item in logs
    ]
