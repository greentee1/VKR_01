from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog, QMessageBox,
)


class ReportsWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Отчётность")
        self.resize(600, 320)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Формирование отчётов"))
        layout.addWidget(QLabel(
            "Отчёты формируются на сервере и сохраняются на диск клиента."
        ))
        for caption, callback in [
            ("Журнал аудита (DOCX)", self.audit_docx),
            ("Пользователи (XLSX)", self.users_xlsx),
            ("Файлы (XLSX)", self.files_xlsx),
        ]:
            button = QPushButton(caption)
            button.clicked.connect(callback)
            layout.addWidget(button)
        layout.addStretch()

    def _save(self, default_name, loader, filter_text):
        target, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", default_name, filter_text)
        if not target:
            return
        try:
            content = loader()
            Path(target).write_bytes(content)
            QMessageBox.information(self, "Отчёт", "Отчёт сохранён.")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", str(exc))

    def audit_docx(self):
        self._save("audit_report.docx", self.api.download_audit_docx, "DOCX (*.docx)")

    def users_xlsx(self):
        self._save("users_report.xlsx", self.api.download_users_xlsx, "XLSX (*.xlsx)")

    def files_xlsx(self):
        self._save("files_report.xlsx", self.api.download_files_xlsx, "XLSX (*.xlsx)")