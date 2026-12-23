from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QStackedWidget, QLineEdit, QFormLayout,
    QGroupBox, QMessageBox,
)


class SettingsWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("КСЗИ — Настройки системы")
        self.resize(820, 520)
        self.init_ui()

    def init_ui(self):
        root = QVBoxLayout(self)
        root.addWidget(QLabel("Настройки системы"))
        body = QHBoxLayout()
        self.menu = QListWidget()
        self.menu.addItems([
            "Подключение к серверу", "Файловое хранилище",
            "Мониторинг безопасности", "Резервное копирование",
            "О программе",
        ])
        self.pages = QStackedWidget()
        self.pages.addWidget(self.server_page())
        self.pages.addWidget(self.info_page(
            "Защита документов",
            [("Шифрование", "AES-256-GCM"),
             ("Контроль целостности", "SHA-256"),
             ("Ограничение размера", "10 МБ")],
            "Ключ шифрования хранится на сервере и не отображается клиенту."
        ))
        self.pages.addWidget(self.info_page(
            "Мониторинг",
            [("Контроль попыток входа", "Предусмотрен"),
             ("Журналирование", "Предусмотрено")],
            "Пороговые значения мониторинга задаются серверной реализацией."
        ))
        self.pages.addWidget(self.info_page(
            "Резервное копирование",
            [("Инструмент", "pg_dump"),
             ("Формат", "PostgreSQL custom dump"),
             ("Охват", "Только база данных")],
            "Файловое хранилище и ключ шифрования в дамп БД не входят."
        ))
        self.pages.addWidget(self.info_page(
            "КСЗИ «Университет»",
            [("Версия комплекта", "0.4.0"),
             ("Python", "3.12"),
             ("Клиент", "PySide6"),
             ("Сервер", "FastAPI"),
             ("СУБД", "PostgreSQL")],
            "Учебный проект дипломной работы."
        ))
        self.menu.currentRowChanged.connect(self.pages.setCurrentIndex)
        body.addWidget(self.menu)
        body.addWidget(self.pages, 1)
        root.addLayout(body)
        self.menu.setCurrentRow(0)

    def server_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        group = QGroupBox("Параметры подключения")
        form = QFormLayout(group)
        self.url = QLineEdit(self.api.base_url)
        form.addRow("Адрес API:", self.url)
        save = QPushButton("Применить в текущем сеансе")
        save.clicked.connect(self.save_url)
        layout.addWidget(group)
        layout.addWidget(save)
        layout.addStretch()
        return page

    def save_url(self):
        value = self.url.text().strip().rstrip("/")
        if not value.startswith(("http://", "https://")) or any(c.isspace() for c in value):
            QMessageBox.warning(self, "Адрес API", "Введите корректный URL.")
            return
        self.api.base_url = value
        QMessageBox.information(
            self, "Настройки",
            "Адрес изменён до завершения текущего сеанса. "
            "Для сетевого использования настройте HTTPS."
        )

    def info_page(self, title, rows, note):
        page = QWidget()
        layout = QVBoxLayout(page)
        group = QGroupBox(title)
        form = QFormLayout(group)
        for key, value in rows:
            form.addRow(key + ":", QLabel(value))
        layout.addWidget(group)
        label = QLabel(note)
        label.setWordWrap(True)
        layout.addWidget(label)
        layout.addStretch()
        return page
