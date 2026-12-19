"""Планировщик резервного копирования. Запускается отдельным процессом."""
import os
import time
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
from server.backup import create_database_backup
from server.storage_backup import create_storage_backup

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
INTERVAL_HOURS = max(1, int(os.getenv("BACKUP_INTERVAL_HOURS", "24")))


def run_backups():
    for label, operation in (("PostgreSQL", create_database_backup), ("Файловое хранилище", create_storage_backup)):
        try:
            result = operation()
            logging.info("%s: создана копия %s", label, result.get("filename"))
        except Exception:
            logging.exception("Ошибка резервного копирования: %s", label)


def main():
    logging.info("Планировщик запущен; интервал: %s ч.", INTERVAL_HOURS)
    while True:
        run_backups()
        time.sleep(INTERVAL_HOURS * 3600)


if __name__ == "__main__":
    main()
