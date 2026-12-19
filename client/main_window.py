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
