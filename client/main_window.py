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
    def change_section(self, section: str):
        if section == "Пользователи":
            roles = set((self.api.user or {}).get("roles", []))
            if not roles.intersection({"admin", "security_specialist"}):
                self.description.setText(
                    "Недостаточно прав для просмотра пользователей."
                )
                return

            from client.users_window import UsersWindow

            self.users_window = UsersWindow(self.api)
            self.users_window.show()
            self.description.setText("Открыто окно управления пользователями.")
            return

        if section == "Журнал событий":
            roles = set((self.api.user or {}).get("roles", []))
            if not roles.intersection({"admin", "security_specialist"}):
                self.description.setText(
                    "Недостаточно прав для просмотра журнала аудита."
                )
                return
            from client.audit_window import AuditWindow
            self.audit_window = AuditWindow(self.api)
            self.audit_window.show()
            self.description.setText("Открыто окно журнала аудита.")
            return

        if section == "Резервное копирование":
            roles = set((self.api.user or {}).get("roles", []))
            if "admin" not in roles:
                self.description.setText(
                    "Создавать резервные копии может только администратор."
                )
                return
            from client.backup_window import BackupWindow
            self.backup_window = BackupWindow(self.api)
            self.backup_window.show()
            self.description.setText("Открыто окно резервного копирования.")
            return

        if section == "Файловое хранилище":
            from client.files_window import FilesWindow
            self.files_window = FilesWindow(self.api)
            self.files_window.show()
            self.description.setText("Открыто защищённое файловое хранилище.")
            return

        if section == "Настройки":
            from client.settings_window import SettingsWindow
            self.settings_window = SettingsWindow(self.api)
            self.settings_window.show()
            self.description.setText("Открыта панель настроек системы.")
            return

        if section == "Справка":
            from client.help_window import HelpWindow
            self.help_window = HelpWindow()
            self.help_window.show()
            self.description.setText("Открыта справка пользователя.")
            return

        if section == "Управление ролями":
            roles = set((self.api.user or {}).get("roles", []))
            if "admin" not in roles:
                self.description.setText(
                    "Изменять роли может только администратор."
                )
                return
            self.description.setText(
                "Изменение ролей выполняется в окне «Пользователи»."
            )
            return

        self.description.setText(
            f"Раздел «{section}».\\n"
            "Интерфейс раздела подготовлен. Его бизнес-функции "
            "будут добавлены на следующих этапах разработки."
        )
    def logout(self):
        answer = QMessageBox.question(
            self,
            "Выход",
            "Вы действительно хотите завершить сеанс?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.api.logout()
            self.close()
            self.on_logout()
