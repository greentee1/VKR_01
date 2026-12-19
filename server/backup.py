import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.engine import make_url


def create_database_backup() -> dict:
    """Создаёт логический дамп PostgreSQL через pg_dump."""

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Не задан DATABASE_URL.")

    url = make_url(database_url)
    if url.get_backend_name() != "postgresql":
        raise RuntimeError("Резервное копирование поддерживает PostgreSQL.")
    if not url.database:
        raise RuntimeError("В DATABASE_URL не указано имя базы данных.")

    pg_dump = os.getenv("PG_DUMP_PATH", "pg_dump")
    backup_dir = Path(os.getenv("BACKUP_DIR", "backups")).resolve()
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"kszi_db_{timestamp}.dump"
    destination = backup_dir / filename
    temporary = backup_dir / f".{filename}.tmp"

    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password  # make_url уже декодировал

    command = [
        pg_dump,
        "--host", url.host or "localhost",
        "--port", str(url.port or 5432),
        "--username", url.username or "",
        "--dbname", url.database,
        "--format=custom",
        "--no-password",
        "--file", str(temporary),
    ]

    try:
        completed = subprocess.run(
            command,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                "pg_dump завершился с ошибкой: "
                + (completed.stderr.strip() or "подробности отсутствуют")
            )
        if not temporary.is_file() or temporary.stat().st_size == 0:
            raise RuntimeError("pg_dump не создал корректный файл дампа.")
        size_bytes = temporary.stat().st_size
        temporary.replace(destination)
    except FileNotFoundError as exc:
        temporary.unlink(missing_ok=True)
        if exc.filename and str(exc.filename) == pg_dump:
            raise RuntimeError(
                "Не найден pg_dump. Установите PostgreSQL client tools "
                "или задайте PG_DUMP_PATH в .env."
            ) from exc
        raise RuntimeError(f"Не удалось создать файл дампа: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(
            "pg_dump не завершился за отведённое время (300 с)."
        ) from exc
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return {
        "filename": filename,
        "path": str(destination),
        "size_bytes": size_bytes,
        "scope": "database_only",
        "message": (
            "Создан дамп базы PostgreSQL. Файловое хранилище "
            "в текущей версии ещё не реализовано."
        ),
    }