from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout


class ProfileWindow(QWidget):
    """Отдельное окно профиля; данные получает от API-клиента."""

    def __init__(self, user: dict):
        super().__init__()
        self.setWindowTitle("Личный кабинет")
        self.resize(450, 300)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Личный кабинет пользователя"))
        layout.addWidget(QLabel(f"ID: {user.get('id', '—')}"))
        layout.addWidget(QLabel(f"Логин: {user.get('username', '—')}"))
        layout.addWidget(QLabel(f"ФИО: {user.get('full_name') or 'Не указано'}"))
        layout.addWidget(QLabel(f"Email: {user.get('email') or 'Не указан'}"))
        layout.addWidget(QLabel(f"Роли: {', '.join(user.get('roles', []))}"))
