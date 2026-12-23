from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
)


class IntegrityWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Проверка целостности")
        self.resize(950, 560)
        self.init_ui()
        self.load_files()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Проверка целостности файлов (SHA-256)"))
        buttons = QHBoxLayout()
        check = QPushButton("Проверить выбранный")
        check.clicked.connect(self.verify_selected)
        refresh = QPushButton("Обновить список")
        refresh.clicked.connect(self.load_files)
        buttons.addWidget(check)
        buttons.addWidget(refresh)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Имя файла", "Размер, байт", "Дата"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        self.result = QLabel("Ожидание")
        self.result.setWordWrap(True)
        layout.addWidget(self.result)

    def load_files(self):
        try:
            records = self.api.list_files()
            self.table.setRowCount(len(records))
            for row, record in enumerate(records):
                values = [
                    record.get("id"), record.get("filename"),
                    record.get("size"), record.get("created_at"),
                ]
                for col, value in enumerate(values):
                    self.table.setItem(row, col, QTableWidgetItem(str(value or "")))
            self.table.resizeColumnsToContents()
            self.result.setText(f"Файлов: {len(records)}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def verify_selected(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            QMessageBox.warning(self, "Выбор файла", "Выберите документ.")
            return
        file_id = int(self.table.item(row, 0).text())
        try:
            result = self.api.verify_file(file_id)
            status = "совпадает" if result.get("matches") else "НЕ совпадает"
            self.result.setText(
                f"Файл id={file_id} ({result.get('filename')}): SHA-256 {status}.\n"
                f"Ожидалось: {result.get('expected_sha256')}\n"
                f"Получено:  {result.get('actual_sha256')}"
            )
            if not result.get("matches"):
                QMessageBox.warning(self, "Целостность", "Контрольная сумма не совпадает.")
            else:
                QMessageBox.information(self, "Целостность", "Файл цел.")
        except Exception as exc:
            self.result.setText("Ошибка проверки")
            QMessageBox.critical(self, "Ошибка", str(exc))