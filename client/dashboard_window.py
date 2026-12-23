from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QMessageBox


class DashboardWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Главная")
        self.resize(600, 400)
        self.init_ui()
        self.refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Сводка по системе"))
        self.summary = QLabel("Загрузка...")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.refresh)
        layout.addWidget(refresh)
        layout.addStretch()

    def refresh(self):
        try:
            files = self.api.list_files()
            roles = set((self.api.user or {}).get("roles", []))
            users_count = "—"
            if roles.intersection({"admin", "security_specialist"}):
                users_count = str(len(self.api.get_users()))
            self.summary.setText(
                f"Пользователей: {users_count}\n"
                f"Доступных файлов: {len(files)}"
            )
        except Exception as exc:
            self.summary.setText("Не удалось получить сводку.")
            QMessageBox.critical(self, "Ошибка", str(exc))