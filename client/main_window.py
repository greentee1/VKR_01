from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QMessageBox,
)


class MainWindow(QMainWindow):
    SECTIONS = [
        "Главная",
        "Личный кабинет",
        "Пользователи",
        "Управление ролями",
        "Файловое хранилище",
        "Шифрование файлов",
        "Проверка целостности",
        "Журнал событий",
        "Мониторинг безопасности",
        "Резервное копирование",
        "Отчёты",
        "Настройки",
        "Справка",
    ]
    def __init__(self, api_client, on_logout):
        super().__init__()
        self.api = api_client
        self.on_logout = on_logout
        self.users_window = None
        self.audit_window = None
        self.backup_window = None
        self.files_window = None
        self.settings_window = None
        self.help_window = None

        self.setWindowTitle("Программа")
        self.resize(1100, 700)
        self.setStyleSheet("""
            QMainWindow { background: #f1f5f9; }
            QListWidget {
                background: #1e293b; color: white;
                border: none; padding: 8px;
            }
            QListWidget::item { padding: 12px; }
            QListWidget::item:selected { background: #2563eb; }
            QPushButton {
                background: #dc2626; color: white; border: none;
                border-radius: 5px; padding: 9px 16px;
            }
        """)

        user = self.api.user or {}
        display_name = user.get("full_name") or user.get("username", "Пользователь")
        roles = ", ".join(user.get("roles", [])) or "Роль не назначена"

        central = QWidget()
        layout = QHBoxLayout(central)

        self.menu = QListWidget()
        self.menu.addItems(self.SECTIONS)

        content = QWidget()
        content_layout = QVBoxLayout(content)

        welcome = QLabel(f"Добро пожаловать, {display_name}!")
        welcome.setStyleSheet(
            "font-size: 23px; font-weight: bold; color: #1e293b;"
        )
        role_label = QLabel(f"Роли: {roles}")
        role_label.setStyleSheet("color: #475569;")

        self.description = QLabel("Выберите раздел в меню слева.")
        self.description.setWordWrap(True)
        self.description.setStyleSheet("font-size: 16px; color: #334155;")

        self.menu.currentTextChanged.connect(self.change_section)

        logout_button = QPushButton("Выйти из системы")
        logout_button.clicked.connect(self.logout)

        content_layout.addWidget(welcome)
        content_layout.addWidget(role_label)
        content_layout.addSpacing(25)
        content_layout.addWidget(self.description)
        content_layout.addStretch()
        content_layout.addWidget(logout_button)

        layout.addWidget(self.menu, 1)
        layout.addWidget(content, 3)
        self.setCentralWidget(central)
        self.menu.setCurrentRow(0)
