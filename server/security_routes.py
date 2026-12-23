from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import AuditLog, LoginAttempt, User
from server.permissions import require_roles

router = APIRouter(prefix="/security", tags=["Мониторинг безопасности"])


@router.get("/monitoring")
def monitoring(
    hours: int = 24,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "security_specialist")
    ),
):
    hours = max(1, min(hours, 24 * 30))
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)

    total_attempts = db.query(func.count(LoginAttempt.id)).filter(
        LoginAttempt.attempted_at >= since
    ).scalar() or 0

    failed_attempts = db.query(func.count(LoginAttempt.id)).filter(
        LoginAttempt.attempted_at >= since,
        LoginAttempt.successful.is_(False),
    ).scalar() or 0

    successful_attempts = total_attempts - failed_attempts

    recent_failures = (
        db.query(LoginAttempt)
        .filter(
            LoginAttempt.attempted_at >= since,
            LoginAttempt.successful.is_(False),
        )
        .order_by(LoginAttempt.attempted_at.desc())
        .limit(50)
        .all()
    )

    # Группировка неуспешных попыток по логину — кандидаты на brute force.
    suspicious = (
        db.query(
            LoginAttempt.username,
            func.count(LoginAttempt.id).label("failures"),
        )
        .filter(
            LoginAttempt.attempted_at >= since,
            LoginAttempt.successful.is_(False),
        )
        .group_by(LoginAttempt.username)
        .having(func.count(LoginAttempt.id) >= 5)
        .order_by(func.count(LoginAttempt.id).desc())
        .limit(20)
        .all()
    )

    audit_denied = db.query(func.count(AuditLog.id)).filter(
        AuditLog.created_at >= since,
        AuditLog.action == "access_denied",
    ).scalar() or 0

    audit_integrity = db.query(func.count(AuditLog.id)).filter(
        AuditLog.created_at >= since,
        AuditLog.action == "file_integrity_failed",
    ).scalar() or 0

    return {
        "period_hours": hours,
        "login_attempts": {
            "total": total_attempts,
            "successful": successful_attempts,
            "failed": failed_attempts,
        },
        "recent_failures": [
            {
                "id": item.id,
                "username": item.username,
                "attempted_at": item.attempted_at,
            }
            for item in recent_failures
        ],
        "suspicious_usernames": [
            {"username": row.username, "failures": row.failures}
            for row in suspicious
        ],
        "audit": {
            "access_denied": audit_denied,
            "file_integrity_failed": audit_integrity,
        },
    }