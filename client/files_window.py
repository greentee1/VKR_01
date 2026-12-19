from pathlib import Path

import requests
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox,
)


class FilesWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Защищённое файловое хранилище")
        self.resize(950, 600)
        self.init_ui()
        self.load_files()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Защищённое файловое хранилище"))
        buttons = QHBoxLayout()
        for caption, callback in [
            ("Загрузить", self.upload_file),
            ("Скачать", self.download_file),
            ("Удалить", self.delete_file),
            ("Обновить", self.load_files),
        ]:
            button = QPushButton(caption)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Имя файла", "Размер, байт", "Загрузил (ID)", "Дата"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        self.status = QLabel("Ожидание")
        layout.addWidget(self.status)

    def headers(self):
        if not self.api.token:
            raise RuntimeError("Необходимо войти в систему повторно.")
        return {"Authorization": f"Bearer {self.api.token}"}

    def selected_id(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            QMessageBox.warning(self, "Выбор файла", "Выберите документ.")
            return None
        return int(self.table.item(row, 0).text())

