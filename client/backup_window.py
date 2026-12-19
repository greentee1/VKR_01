from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QMessageBox,
)


class BackupWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Резервное копирование")
        self.resize(800, 520)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Резервное копирование базы данных")
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 10px;")
        layout.addWidget(title)
        layout.addWidget(QLabel(
            "Текущая версия создаёт дамп PostgreSQL. "
            "Файловое хранилище пока не входит в резервную копию."
        ))
        self.status_label = QLabel("Состояние: ожидание команды")
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        self.create_button = QPushButton("Создать резервную копию")
        self.create_button.clicked.connect(self.create_backup)
        clear_button = QPushButton("Очистить журнал")
        clear_button.clicked.connect(lambda: self.log_output.clear())
        buttons.addWidget(self.create_button)
        buttons.addWidget(clear_button)
        layout.addLayout(buttons)

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        layout.addWidget(self.log_output)

    def create_backup(self):
        answer = QMessageBox.question(
            self, "Подтверждение",
            "Создать резервную копию базы PostgreSQL?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        self.create_button.setEnabled(False)
        self.status_label.setText("Состояние: выполняется...")
        self.log_output.append("Отправлен запрос на создание дампа.")
        try:
            result = self.api.create_backup()
            self.log_output.append(f"Имя файла: {result.get('filename', '—')}")
            self.log_output.append(f"Путь: {result.get('path', '—')}")
            self.log_output.append(f"Размер: {result.get('size_bytes', '—')} байт")
            self.log_output.append(result.get("message", ""))
            self.status_label.setText("Состояние: операция завершена")
            QMessageBox.information(self, "Резервное копирование", "Дамп базы данных создан.")
        except Exception as exc:
            self.status_label.setText("Состояние: ошибка")
            self.log_output.append(f"Ошибка: {exc}")
            QMessageBox.critical(self, "Ошибка резервного копирования", str(exc))
        finally:
            self.create_button.setEnabled(True)