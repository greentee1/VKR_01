from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QMessageBox, QInputDialog,
)


class BackupWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Резервное копирование")
        self.resize(850, 560)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Резервное копирование и восстановление")
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 10px;")
        layout.addWidget(title)
        layout.addWidget(QLabel(
            "Доступны отдельные копии PostgreSQL и зашифрованного файлового хранилища. "
            "Ключ FILE_ENCRYPTION_KEY в архивы не включается."
        ))
        self.status_label = QLabel("Состояние: ожидание команды")
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        actions = [
            ("Копия PostgreSQL", self.create_database_backup),
            ("Копия файлов", self.create_storage_backup),
            ("Список копий файлов", self.list_storage_backups),
            ("Проверить архив", self.verify_storage_backup),
        ]
        for label, callback in actions:
            button = QPushButton(label)
            button.clicked.connect(callback)
            buttons.addWidget(button)

        self.restore_button = QPushButton("Восстановить файлы")
        self.restore_button.clicked.connect(self.restore_storage_backup)
        roles = set((self.api.user or {}).get("roles", []))
        self.restore_button.setVisible("admin" in roles)
        buttons.addWidget(self.restore_button)
        layout.addLayout(buttons)
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        layout.addWidget(self.log_output)

    def _run(self, title, callback):
        self.status_label.setText(f"Состояние: {title}...")
        try:
            result = callback()
            self.log_output.append(str(result))
            self.status_label.setText("Состояние: операция завершена")
            QMessageBox.information(self, title, "Операция успешно завершена.")
        except Exception as exc:
            self.status_label.setText("Состояние: ошибка")
            self.log_output.append(f"Ошибка: {exc}")
            QMessageBox.critical(self, "Ошибка", str(exc))

    def create_database_backup(self):
        self._run("Создание дампа PostgreSQL", self.api.create_backup)

    def create_storage_backup(self):
        self._run("Создание архива файлов", self.api.create_storage_backup)

    def list_storage_backups(self):
        self._run("Список архивов", self.api.list_storage_backups)

    def _choose_backup(self, title):
        backups = self.api.list_storage_backups()
        names = [item["filename"] for item in backups]
        if not names:
            QMessageBox.information(self, title, "Архивы файлового хранилища не найдены.")
            return None
        selected, accepted = QInputDialog.getItem(self, title, "Выберите архив:", names, 0, False)
        return selected if accepted else None

    def verify_storage_backup(self):
        def operation():
            filename = self._choose_backup("Проверка архива")
            if not filename:
                return {"message": "Операция отменена"}
            return self.api.verify_storage_backup(filename)
        self._run("Проверка архива", operation)

    def restore_storage_backup(self):
        filename = self._choose_backup("Восстановление файлов")
        if not filename:
            return
        answer = QMessageBox.warning(
            self, "Подтверждение восстановления",
            "Файлы будут восстановлены без перезаписи существующих. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._run("Восстановление файлов", lambda: self.api.restore_storage_backup(filename))
