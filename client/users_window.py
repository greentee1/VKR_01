from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QMessageBox,
    QInputDialog,
    QLineEdit,
    QFormLayout,
    QDialog,
    QComboBox,
)


AVAILABLE_ROLES = [
    ("admin", "Администратор"),
    ("security_specialist", "Специалист ИБ"),
    ("employee", "Сотрудник"),
]


class CreateUserDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Создание пользователя")
        self.setMinimumWidth(360)

        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.full_name = QLineEdit()
        self.email = QLineEdit()
        self.role = QComboBox()
        for role_code, role_title in AVAILABLE_ROLES:
            self.role.addItem(role_title, role_code)

        form = QFormLayout()
        form.addRow("Логин:", self.username)
        form.addRow("Пароль (от 12 символов):", self.password)
        form.addRow("ФИО:", self.full_name)
        form.addRow("Email:", self.email)
        form.addRow("Роль:", self.role)

        buttons = QHBoxLayout()
        create_button = QPushButton("Создать")
        cancel_button = QPushButton("Отмена")
        create_button.clicked.connect(self.accept)
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(create_button)
        buttons.addWidget(cancel_button)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)

    def values(self):
        return {
            "username": self.username.text().strip(),
            "password": self.password.text(),
            "full_name": self.full_name.text().strip(),
            "email": self.email.text().strip(),
            "role": self.role.currentData(),
        }


class UsersWindow(QWidget):
    def __init__(self, api_client):
        super().__init__()
        self.api = api_client
        self.setWindowTitle("Управление пользователями")
        self.resize(900, 520)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Логин", "ФИО", "Email", "Роли", "Активен"]
        )
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        self.refresh_button = QPushButton("Обновить")
        self.create_button = QPushButton("Создать пользователя")
        self.role_button = QPushButton("Изменить роль")
        self.status_button = QPushButton("Изменить статус")

        self.refresh_button.clicked.connect(self.refresh)
        self.create_button.clicked.connect(self.create_user)
        self.role_button.clicked.connect(self.change_role)
        self.status_button.clicked.connect(self.change_status)

        is_admin = "admin" in (self.api.user or {}).get("roles", [])
        self.create_button.setVisible(is_admin)
        self.role_button.setVisible(is_admin)
        self.status_button.setVisible(is_admin)

        buttons = QHBoxLayout()
        for button in (
            self.refresh_button,
            self.create_button,
            self.role_button,
            self.status_button,
        ):
            buttons.addWidget(button)

        layout = QVBoxLayout(self)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

        self.refresh()

    def selected_user_id(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(
                self, "Выбор пользователя", "Сначала выберите пользователя."
            )
            return None
        return int(self.table.item(row, 0).text())

    def refresh(self):
        try:
            users = self.api.get_users()
            self.table.setRowCount(len(users))
            for row, user in enumerate(users):
                values = [
                    user.get("id"),
                    user.get("username"),
                    user.get("full_name") or "",
                    user.get("email") or "",
                    ", ".join(user.get("roles", [])),
                    "Да" if user.get("is_active") else "Нет",
                ]
                for column, value in enumerate(values):
                    self.table.setItem(
                        row, column, QTableWidgetItem(str(value))
                    )
            self.table.resizeColumnsToContents()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Ошибка загрузки",
                f"Не удалось получить список пользователей.\n{exc}",
            )

    def create_user(self):
        dialog = CreateUserDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return

        data = dialog.values()
        if not data["username"] or len(data["password"]) < 12:
            QMessageBox.warning(
                self,
                "Проверка данных",
                "Укажите логин и пароль длиной не менее 12 символов.",
            )
            return

        try:
            self.api.create_user(**data)
            QMessageBox.information(
                self, "Готово", "Пользователь успешно создан."
            )
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(
                self, "Ошибка создания", str(exc)
            )

    def change_role(self):
        user_id = self.selected_user_id()
        if user_id is None:
            return

        labels = [title for _, title in AVAILABLE_ROLES]
        selected, ok = QInputDialog.getItem(
            self,
            "Изменение роли",
            "Выберите новую роль:",
            labels,
            0,
            False,
        )
        if not ok:
            return

        role_code = dict((title, code) for code, title in AVAILABLE_ROLES)[selected]
        try:
            self.api.update_user_role(user_id, role_code)
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка изменения роли", str(exc))

    def change_status(self):
        user_id = self.selected_user_id()
        if user_id is None:
            return

        row = self.table.currentRow()
        currently_active = self.table.item(row, 5).text() == "Да"
        new_status = not currently_active

        try:
            self.api.update_user_status(user_id, new_status)
            self.refresh()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка изменения статуса", str(exc))
