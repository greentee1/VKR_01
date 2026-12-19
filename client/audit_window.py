from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QLineEdit, QComboBox,
)


class AuditWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.logs = []
        self.setWindowTitle("КСЗИ — Журнал аудита")
        self.resize(1050, 650)
        self.init_ui()
        self.load_logs()

    def init_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("Журнал аудита информационной безопасности")
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 10px;")
        layout.addWidget(title)

        filters = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по действию или описанию...")
        self.search_input.textChanged.connect(self.apply_filters)
        self.action_filter = QComboBox()
        self.action_filter.addItem("Все действия")
        self.action_filter.currentTextChanged.connect(self.apply_filters)
        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.load_logs)
        filters.addWidget(self.search_input)
        filters.addWidget(self.action_filter)
        filters.addWidget(refresh)
        layout.addLayout(filters)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "ID пользователя", "Действие", "Описание", "Дата и время"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        self.status_label = QLabel("Ожидание данных")
        layout.addWidget(self.status_label)

    def load_logs(self):
        try:
            response = self.api.get_audit_logs()
            self.logs = response
            self.update_action_filter()
            self.apply_filters()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить журнал аудита:\n{exc}")

    def update_action_filter(self):
        current = self.action_filter.currentText()
        actions = sorted({str(item.get("action", "")) for item in self.logs if item.get("action")})
        self.action_filter.blockSignals(True)
        self.action_filter.clear()
        self.action_filter.addItem("Все действия")
        self.action_filter.addItems(actions)
        index = self.action_filter.findText(current)
        if index >= 0:
            self.action_filter.setCurrentIndex(index)
        self.action_filter.blockSignals(False)

    def apply_filters(self):
        query = self.search_input.text().lower().strip()
        selected = self.action_filter.currentText()
        rows = [
            item for item in self.logs
            if (selected == "Все действия" or item.get("action") == selected)
            and query in f"{item.get('action', '')} {item.get('details', '')}".lower()
        ]
        self.table.setRowCount(len(rows))
        for row, log in enumerate(rows):
            created = log.get("created_at") or ""
            if isinstance(created, str):
                try:
                    created = datetime.fromisoformat(created.replace("Z", "+00:00")).strftime("%d.%m.%Y %H:%M:%S")
                except ValueError:
                    pass
            values = [
                log.get("id", ""),
                log.get("user_id") if log.get("user_id") is not None else "Не указан",
                log.get("action", ""),
                log.get("details", ""),
                created,
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.status_label.setText(f"Показано записей: {len(rows)} из {len(self.logs)}")
