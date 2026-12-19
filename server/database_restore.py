"""Офлайн-восстановление PostgreSQL из custom-format дампа.

Запуск: python -m server.database_restore ИМЯ.dump --confirm
Операция изменяет целевую БД; предварительно остановите сервер приложения.
"""
import argparse
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
PROJECT_DIR = Path(__file__).resolve().parent.parent


def restore_database_backup(filename: str, confirm: bool = False) -> dict:
    if not confirm:
        raise RuntimeError("Для подтверждения разрушительной операции передайте --confirm.")
    if not filename or Path(filename).name != filename or "/" in filename or "\\" in filename:
        raise ValueError("Некорректное имя файла дампа.")
    backup_dir = Path(os.getenv("BACKUP_DIR", str(PROJECT_DIR / "backups"))).resolve()
    source = (backup_dir / filename).resolve()
    if source.parent != backup_dir or not source.is_file() or source.suffix != ".dump":
        raise FileNotFoundError("Дамп не найден в BACKUP_DIR.")
    raw_url = os.getenv("DATABASE_URL")
    if not raw_url:
        raise RuntimeError("Не задан DATABASE_URL.")
    url = make_url(raw_url)
    if url.get_backend_name() != "postgresql" or not url.database:
        raise RuntimeError("DATABASE_URL должен указывать на PostgreSQL.")
    pg_restore = os.getenv("PG_RESTORE_PATH", "pg_restore")
    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password
    command = [pg_restore, "--clean", "--if-exists", "--single-transaction",
               "--no-owner", "--no-privileges", "--host", url.host or "localhost",
               "--port", str(url.port or 5432), "--username", url.username or "",
               "--dbname", url.database, str(source)]
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=1800)
    if result.returncode:
        raise RuntimeError("pg_restore завершился с ошибкой: " + (result.stderr.strip() or "нет подробностей"))
    return {"filename": filename, "database": url.database, "message": "Восстановление завершено."}


def main():
    parser = argparse.ArgumentParser(description="Восстановление PostgreSQL из резервной копии")
    parser.add_argument("filename")
    parser.add_argument("--confirm", action="store_true", help="Подтвердить изменение целевой БД")
    args = parser.parse_args()
    print(restore_database_backup(args.filename, confirm=args.confirm))


if __name__ == "__main__":
    main()
