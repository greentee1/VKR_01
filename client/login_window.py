from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)


class LoginWindow(QWidget):
    def __init__(self, api_client, on_success):
        super().__init__()
        self.api = api_client
        self.on_success = on_success

        self.setWindowTitle("КСЗИ «Университет» — Авторизация")
        self.setFixedSize(430, 340)
        self.setStyleSheet("""
            QWidget { background: #f3f5f8; font-size: 14px; }
            QLineEdit {
                background: white; border: 1px solid #cbd5e1;
                border-radius: 6px; padding: 10px;
            }
            QPushButton {
                background: #2563eb; color: white; border: none;
                border-radius: 6px; padding: 11px; font-weight: bold;
            }
            QPushButton:hover { background: #1d4ed8; }
            QPushButton:disabled { background: #94a3b8; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(35, 30, 35, 30)
        layout.setSpacing(12)

        title = QLabel("КСЗИ «Университет»")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-size: 23px; font-weight: bold; color: #1e293b;"
        )

        subtitle = QLabel("Комплексная система защиты информации")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #64748b;")

        self.username = QLineEdit()
        self.username.setPlaceholderText("Логин")
        self.username.setMaxLength(100)

        self.password = QLineEdit()
        self.password.setPlaceholderText("Пароль")
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setMaxLength(128)
        self.password.returnPressed.connect(self.authenticate)

        self.login_button = QPushButton("Войти")
        self.login_button.clicked.connect(self.authenticate)

        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(15)
        layout.addWidget(self.username)
        layout.addWidget(self.password)
        layout.addWidget(self.login_button)
        layout.addStretch()

    def authenticate(self):
        username = self.username.text().strip()
        password = self.password.text()

        if not username or not password:
            QMessageBox.warning(self, "Проверка данных", "Введите логин и пароль.")
            return

        self.login_button.setEnabled(False)
        self.login_button.setText("Проверка...")
        try:
            success, message = self.api.login(username, password)
        finally:
            self.login_button.setEnabled(True)
            self.login_button.setText("Войти")

        if success:
            self.password.clear()
            self.on_success()
        else:
            QMessageBox.warning(self, "Авторизация", message)
            self.password.clear()
            self.password.setFocus()
