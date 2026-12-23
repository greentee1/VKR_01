"""Отчёты в форматах DOCX и XLSX."""

import io
from datetime import datetime, timezone
from urllib.parse import quote

from docx import Document
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from openpyxl import Workbook
from sqlalchemy.orm import Session

from server.database import get_db
from server.models import AuditLog, StoredFile, User
from server.permissions import require_roles

router = APIRouter(prefix="/reports", tags=["Отчётность"])


def _content_disposition(name: str) -> str:
    safe = name.replace("\\", "_").replace("/", "_").replace('"', "_")
    return f'attachment; filename="report"; filename*=UTF-8\'\'{quote(safe)}'


@router.get("/audit.docx")
def audit_report_docx(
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

    document = Document()
    document.add_heading("КСЗИ «Университет» — журнал аудита", level=1)
    document.add_paragraph(
        f"Сформирован: {datetime.now(timezone.utc).strftime('%d.%m.%Y %H:%M:%S UTC')}"
    )
    document.add_paragraph(f"Записей: {len(logs)}")

    table = document.add_table(rows=1, cols=5)
    table.style = "Light Grid Accent 1"
    header = table.rows[0].cells
    for idx, title in enumerate(["ID", "ID пользователя", "Действие", "Описание", "Дата и время"]):
        header[idx].text = title

    for item in logs:
        row = table.add_row().cells
        row[0].text = str(item.id)
        row[1].text = str(item.user_id) if item.user_id is not None else "—"
        row[2].text = item.action or ""
        row[3].text = item.details or ""
        row[4].text = item.created_at.strftime("%d.%m.%Y %H:%M:%S") if item.created_at else ""

    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return Response(
        content=buffer.read(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": _content_disposition("audit_report.docx")},
    )


@router.get("/users.xlsx")
def users_report_xlsx(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "security_specialist")
    ),
):
    users = db.query(User).order_by(User.id).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Пользователи"
    sheet.append(["ID", "Логин", "ФИО", "Email", "Роли", "Активен", "Создан"])

    for user in users:
        sheet.append([
            user.id,
            user.username,
            user.full_name or "",
            user.email or "",
            ", ".join(role.name for role in user.roles),
            "Да" if user.is_active else "Нет",
            user.created_at.strftime("%d.%m.%Y %H:%M:%S") if user.created_at else "",
        ])

    for column_cells in sheet.columns:
        length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[column_cells[0].column_letter].width = min(length + 2, 60)

    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return Response(
        content=buffer.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": _content_disposition("users_report.xlsx")},
    )


@router.get("/files.xlsx")
def files_report_xlsx(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("admin", "security_specialist")
    ),
):
    records = db.query(StoredFile).order_by(StoredFile.created_at.desc()).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Файлы"
    sheet.append(["ID", "Имя файла", "Размер, байт", "Загрузил (ID)", "SHA-256", "Дата"])

    for record in records:
        sheet.append([
            record.id,
            record.filename,
            record.file_size,
            record.uploaded_by,
            record.sha256_hash,
            record.created_at.strftime("%d.%m.%Y %H:%M:%S") if record.created_at else "",
        ])

    for column_cells in sheet.columns:
        length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[column_cells[0].column_letter].width = min(length + 2, 70)

    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return Response(
        content=buffer.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": _content_disposition("files_report.xlsx")},
    )