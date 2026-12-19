"""Резервное копирование зашифрованного файлового хранилища."""
import hashlib
import json
import os
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from server.files import STORAGE_DIR

PROJECT_DIR = Path(__file__).resolve().parent.parent
STORAGE_BACKUP_DIR = Path(os.getenv("STORAGE_BACKUP_DIR", str(PROJECT_DIR / "backups" / "storage"))).resolve()
MAX_ARCHIVE_BYTES = 2 * 1024 * 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_storage_backup() -> dict:
    """Архивирует только зашифрованные файлы; ключи и .env не включаются."""
    STORAGE_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    filename = f"kszi_storage_{stamp}.zip"
    destination = STORAGE_BACKUP_DIR / filename
    fd, temp_name = tempfile.mkstemp(prefix=".storage_backup_", suffix=".tmp", dir=STORAGE_BACKUP_DIR)
    os.close(fd)
    temp_path = Path(temp_name)
    entries = []
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(STORAGE_DIR.iterdir()):
                if path.is_symlink() or not path.is_file() or path.suffix != ".enc":
                    continue
                rel = path.name
                entries.append({"path": rel, "size": path.stat().st_size, "sha256": _sha256(path)})
                archive.write(path, arcname=f"files/{rel}")
            manifest = {"format": "kszi-storage-backup-v1", "created_at": datetime.now(timezone.utc).isoformat(), "file_count": len(entries), "files": entries}
            archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        with zipfile.ZipFile(temp_path, "r") as archive:
            if archive.testzip() is not None:
                raise RuntimeError("Проверка ZIP выявила повреждённый файл.")
        temp_path.replace(destination)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
    return {"filename": filename, "size_bytes": destination.stat().st_size, "file_count": len(entries), "scope": "encrypted_storage_only", "message": "Создан архив зашифрованного файлового хранилища. Ключ FILE_ENCRYPTION_KEY в архив не включён."}


def verify_storage_backup(filename: str) -> dict:
    path = _backup_path(filename)
    if path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("Размер архива превышает допустимый предел.")
    try:
        with zipfile.ZipFile(path, "r") as archive:
            if archive.testzip() is not None:
                raise ValueError("Архив повреждён.")
            names = archive.namelist()
            if names.count("manifest.json") != 1:
                raise ValueError("Отсутствует корректный manifest.json.")
            manifest = json.loads(archive.read("manifest.json"))
            if manifest.get("format") != "kszi-storage-backup-v1":
                raise ValueError("Неизвестный формат архива.")
            expected = set()
            for item in manifest.get("files", []):
                name = item.get("path", "")
                if not name or PurePosixPath(name).name != name or "\\\\" in name or not name.endswith(".enc"):
                    raise ValueError("В манифесте обнаружен недопустимый путь.")
                member = f"files/{name}"
                expected.add(member)
                data = archive.read(member)
                if len(data) != item.get("size") or hashlib.sha256(data).hexdigest() != item.get("sha256"):
                    raise ValueError(f"Контрольная сумма не совпадает: {name}")
            actual = set(names) - {"manifest.json"}
            if actual != expected:
                raise ValueError("Состав архива не соответствует манифесту.")
            return {"filename": filename, "valid": True, "file_count": len(expected), "size_bytes": path.stat().st_size}
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as exc:
        raise ValueError("Архив повреждён или имеет неверный формат.") from exc


def _backup_path(filename: str) -> Path:
    if not filename or Path(filename).name != filename or "/" in filename or "\\\\" in filename or not filename.endswith(".zip"):
        raise ValueError("Некорректное имя резервной копии.")
    path = (STORAGE_BACKUP_DIR / filename).resolve()
    if path.parent != STORAGE_BACKUP_DIR or not path.is_file():
        raise FileNotFoundError("Резервная копия не найдена.")
    return path


def restore_storage_backup(filename: str) -> dict:
    """Восстанавливает файлы без перезаписи существующих; сначала проверяет архив."""
    path = _backup_path(filename)
    verified = verify_storage_backup(filename)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "r") as archive:
        manifest = json.loads(archive.read("manifest.json"))
        staged = []
        try:
            for item in manifest["files"]:
                name = item["path"]
                target = (STORAGE_DIR / name).resolve()
                if target.parent != STORAGE_DIR or target.exists():
                    raise FileExistsError(f"Файл уже существует или путь недопустим: {name}")
                fd, temp_name = tempfile.mkstemp(prefix=".restore_", dir=STORAGE_DIR)
                os.close(fd)
                temp = Path(temp_name)
                temp.write_bytes(archive.read(f"files/{name}"))
                staged.append((temp, target))
            for temp, target in staged:
                temp.replace(target)
        except Exception:
            for temp, _ in staged:
                temp.unlink(missing_ok=True)
            raise
    return {"filename": filename, "restored_files": verified["file_count"], "message": "Файлы восстановлены. Метаданные PostgreSQL восстанавливаются отдельно."}
