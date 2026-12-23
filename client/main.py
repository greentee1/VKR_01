import sys

from PySide6.QtWidgets import QApplication

from client.api_client import APIClient
from client.login_window import LoginWindow
from client.main_window import MainWindow


class ApplicationController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.api = APIClient()
        self.login_window = None
        self.main_window = None
        self.show_login()

    def show_login(self):
        self.login_window = LoginWindow(self.api, self.show_main)
        self.login_window.show()

    def show_main(self):
        if self.login_window is not None:
            self.login_window.close()

        self.main_window = MainWindow(self.api, self.return_to_login)
        self.main_window.show()

    def return_to_login(self):
            if self.main_window is not None:
                self.main_window.close()
                self.main_window = None
            self.show_login()

    def run(self):
        return self.app.exec()


if __name__ == "__main__":
    controller = ApplicationController()
    sys.exit(controller.run())
