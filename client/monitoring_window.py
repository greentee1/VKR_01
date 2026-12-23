from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QComboBox, QMessageBox,
)


class MonitoringWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Мониторинг безопасности")
        self.resize(1000, 620)
        self.init_ui()
        self.refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Мониторинг безопасности"))

        top = QHBoxLayout()
        self.period = QComboBox()
        self.period.addItem("За 1 час", 1)
        self.period.addItem("За 24 часа", 24)
        self.period.addItem("За 7 дней", 168)
        self.period.addItem("За 30 дней", 720)
        self.period.setCurrentIndex(1)
        refresh = QPushButton("Обновить")
        refresh.clicked.connect(self.refresh)
        top.addWidget(QLabel("Период:"))
        top.addWidget(self.period)
        top.addWidget(refresh)
        top.addStretch()
        layout.addLayout(top)

        self.summary = QLabel("—")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        layout.addWidget(QLabel("Подозрительные логины (неуспешных попыток ≥ 5):"))
        self.suspicious = QTableWidget(0, 2)
        self.suspicious.setHorizontalHeaderLabels(["Логин", "Неуспешных попыток"])
        self.suspicious.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.suspicious.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.suspicious)

        layout.addWidget(QLabel("Последние неуспешные попытки входа:"))
        self.failures = QTableWidget(0, 3)
        self.failures.setHorizontalHeaderLabels(["ID", "Логин", "Время"])
        self.failures.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.failures.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.failures)

    def refresh(self):
        try:
            data = self.api.get_monitoring(self.period.currentData())
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))
            return

        attempts = data.get("login_attempts", {})
        audit = data.get("audit", {})
        self.summary.setText(
            f"Период: {data.get('period_hours')} ч.  |  "
            f"Попыток входа: всего {attempts.get('total', 0)}, "
            f"успешно {attempts.get('successful', 0)}, "
            f"неуспешно {attempts.get('failed', 0)}.  |  "
            f"Отказов в доступе: {audit.get('access_denied', 0)}.  |  "
            f"Нарушений целостности: {audit.get('file_integrity_failed', 0)}."
        )

        suspicious = data.get("suspicious_usernames", [])
        self.suspicious.setRowCount(len(suspicious))
        for row, item in enumerate(suspicious):
            self.suspicious.setItem(row, 0, QTableWidgetItem(str(item.get("username") or "—")))
            self.suspicious.setItem(row, 1, QTableWidgetItem(str(item.get("failures", 0))))
        self.suspicious.resizeColumnsToContents()

        failures = data.get("recent_failures", [])
        self.failures.setRowCount(len(failures))
        for row, item in enumerate(failures):
            self.failures.setItem(row, 0, QTableWidgetItem(str(item.get("id"))))
            self.failures.setItem(row, 1, QTableWidgetItem(str(item.get("username") or "—")))
            self.failures.setItem(row, 2, QTableWidgetItem(str(item.get("attempted_at") or "")))
        self.failures.resizeColumnsToContents()
