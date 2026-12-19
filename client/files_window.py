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
    def load_files(self):
        try:
            response = requests.get(
                f"{self.api.base_url}/files/",
                headers=self.headers(), timeout=20,
            )
            response.raise_for_status()
            records = response.json()
            self.table.setRowCount(len(records))
            for row, record in enumerate(records):
                values = [
                    record.get("id"), record.get("filename"),
                    record.get("size"), record.get("uploaded_by"),
                    record.get("created_at"),
                ]
                for col, value in enumerate(values):
                    self.table.setItem(
                        row, col, QTableWidgetItem(str(value or ""))
                    )
            self.table.resizeColumnsToContents()
            self.status.setText(f"Документов: {len(records)}")
        except Exception as exc:
            self.show_error(exc)

    def upload_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите документ")
        if not path:
            return
        try:
            with open(path, "rb") as stream:
                response = requests.post(
                    f"{self.api.base_url}/files/upload",
                    headers=self.headers(),
                    files={"uploaded_file": (Path(path).name, stream)},
                    timeout=60,
                )
            response.raise_for_status()
            QMessageBox.information(self, "Загрузка", "Документ загружен и зашифрован.")
            self.load_files()
        except Exception as exc:
            self.show_error(exc)

    def download_file(self):
        file_id = self.selected_id()
        if file_id is None:
            return
        try:
            response = requests.get(
                f"{self.api.base_url}/files/{file_id}/download",
                headers=self.headers(), timeout=60,
            )
            response.raise_for_status()
            name = self.table.item(self.table.currentRow(), 1).text()
            target, _ = QFileDialog.getSaveFileName(self, "Сохранить документ", name)
            if target:
                Path(target).write_bytes(response.content)
                QMessageBox.information(self, "Скачивание", "Документ сохранён.")
        except Exception as exc:
            self.show_error(exc)

    def delete_file(self):
        file_id = self.selected_id()
        if file_id is None:
            return
        answer = QMessageBox.question(
            self, "Удаление", "Удалить выбранный документ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            response = requests.delete(
                f"{self.api.base_url}/files/{file_id}",
                headers=self.headers(), timeout=30,
            )
            response.raise_for_status()
            self.load_files()
        except Exception as exc:
            self.show_error(exc)

    def show_error(self, exc):
        self.status.setText("Ошибка операции")
        QMessageBox.critical(self, "Ошибка", str(exc))
