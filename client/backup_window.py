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
