from fastapi import FastAPI

from server.auth import router as auth_router
from server.users import router as users_router
from server.audit_routes import router as audit_router
from server.backup_routes import router as backup_router
from server.files import router as files_router
from server.storage_backup_routes import router as storage_backup_router
from server.security_routes import router as security_router
from server.reports import router as reports_router

app = FastAPI(
    title="КСЗИ «Университет»",
    description="Сервер комплексной системы защиты информации университета",
    version="0.6.0",
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(audit_router)
app.include_router(backup_router)
app.include_router(files_router)
app.include_router(storage_backup_router)
app.include_router(security_router)
app.include_router(reports_router)


@app.get("/")
def root():
    return {"message": "Сервер КСЗИ «Университет» работает"}


@app.get("/health")
def health():
    return {"status": "ok"}
