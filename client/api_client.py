import requests


class APIClient:
    """Небольшой клиент для взаимодействия с сервером КСЗИ."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self.user: dict | None = None

    def login(self, username: str, password: str) -> tuple[bool, str]:
        try:
            response = requests.post(
                f"{self.base_url}/auth/login",
                json={"username": username, "password": password},
                timeout=10,
            )

            if response.status_code == 401:
                return False, "Неверный логин или пароль"
            response.raise_for_status()

            token = response.json().get("access_token")
            if not token:
                return False, "Сервер не вернул токен авторизации"

            profile_response = requests.get(
                f"{self.base_url}/auth/me",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            profile_response.raise_for_status()

            self.token = token
            self.user = profile_response.json()
            return True, "Авторизация успешна"

        except requests.ConnectionError:
            return False, "Не удалось подключиться к серверу КСЗИ"
        except requests.Timeout:
            return False, "Время ожидания ответа сервера истекло"
        except requests.RequestException:
            return False, "Ошибка при обращении к серверу"

    def logout(self) -> None:
        self.token = None
        self.user = None


    def _headers(self) -> dict:
        if not self.token:
            raise RuntimeError("Сначала необходимо авторизоваться")
        return {"Authorization": f"Bearer {self.token}"}

    def get_users(self) -> list[dict]:
        response = requests.get(
            f"{self.base_url}/users/",
            headers=self._headers(),
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def create_user(
        self,
        username: str,
        password: str,
        role: str,
        full_name: str = "",
        email: str = "",
    ) -> dict:
        response = requests.post(
            f"{self.base_url}/users/",
            headers=self._headers(),
            json={
                "username": username,
                "password": password,
                "role": role,
                "full_name": full_name or None,
                "email": email or None,
            },
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def update_user_role(self, user_id: int, role: str) -> dict:
        response = requests.put(
            f"{self.base_url}/users/{user_id}/role",
            headers=self._headers(),
            json={"role": role},
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def update_user_status(self, user_id: int, is_active: bool) -> dict:
        response = requests.patch(
            f"{self.base_url}/users/{user_id}/status",
            headers=self._headers(),
            json={"is_active": is_active},
            timeout=15,
        )
        response.raise_for_status()
        return response.json()


    def get_audit_logs(self) -> list[dict]:
        response = requests.get(
            f"{self.base_url}/audit/",
            headers=self._headers(),
            timeout=20,
        )
        response.raise_for_status()
        return response.json()

    def create_backup(self) -> dict:
        response = requests.post(
            f"{self.base_url}/backup/create",
            headers=self._headers(),
            timeout=360,
        )
        response.raise_for_status()
        return response.json()


    def create_storage_backup(self) -> dict:
        response = requests.post(
            f"{self.base_url}/storage-backup/create",
            headers=self._headers(),
            timeout=600,
        )
        response.raise_for_status()
        return response.json()

    def list_storage_backups(self) -> list[dict]:
        response = requests.get(
            f"{self.base_url}/storage-backup/list",
            headers=self._headers(),
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def verify_storage_backup(self, filename: str) -> dict:
        response = requests.post(
            f"{self.base_url}/storage-backup/verify/{filename}",
            headers=self._headers(),
            timeout=120,
        )
        response.raise_for_status()
        return response.json()

    def restore_storage_backup(self, filename: str) -> dict:
        response = requests.post(
            f"{self.base_url}/storage-backup/restore/{filename}",
            headers=self._headers(),
            timeout=600,
        )
        response.raise_for_status()
        return response.json()


    @staticmethod
    def _detail(response) -> str:
        try:
            payload = response.json()
            if isinstance(payload, dict) and payload.get("detail"):
                return str(payload["detail"])
        except Exception:
            pass
        return f"HTTP {response.status_code}"

    def _raise(self, response) -> None:
        if response.status_code >= 400:
            raise RuntimeError(self._detail(response))
        response.raise_for_status()

    # --- Файлы ---
    def list_files(self) -> list[dict]:
        response = requests.get(
            f"{self.base_url}/files/", headers=self._headers(), timeout=20
        )
        self._raise(response)
        return response.json()

    def upload_file(self, path: str) -> dict:
        from pathlib import Path
        name = Path(path).name
        with open(path, "rb") as stream:
            response = requests.post(
                f"{self.base_url}/files/upload",
                headers=self._headers(),
                files={"uploaded_file": (name, stream)},
                timeout=60,
            )
        self._raise(response)
        return response.json()

    def download_file(self, file_id: int) -> bytes:
        response = requests.get(
            f"{self.base_url}/files/{file_id}/download",
            headers=self._headers(), timeout=60,
        )
        self._raise(response)
        return response.content

    def delete_file(self, file_id: int) -> dict:
        response = requests.delete(
            f"{self.base_url}/files/{file_id}",
            headers=self._headers(), timeout=30,
        )
        self._raise(response)
        return response.json()

    def verify_file(self, file_id: int) -> dict:
        response = requests.post(
            f"{self.base_url}/files/{file_id}/verify",
            headers=self._headers(), timeout=60,
        )
        self._raise(response)
        return response.json()

    # --- Мониторинг ---
    def get_monitoring(self, hours: int = 24) -> dict:
        response = requests.get(
            f"{self.base_url}/security/monitoring",
            headers=self._headers(),
            params={"hours": hours},
            timeout=20,
        )
        self._raise(response)
        return response.json()

    # --- Отчёты ---
    def download_audit_docx(self) -> bytes:
        response = requests.get(
            f"{self.base_url}/reports/audit.docx",
            headers=self._headers(), timeout=60,
        )
        self._raise(response)
        return response.content

    def download_users_xlsx(self) -> bytes:
        response = requests.get(
            f"{self.base_url}/reports/users.xlsx",
            headers=self._headers(), timeout=60,
        )
        self._raise(response)
        return response.content

    def download_files_xlsx(self) -> bytes:
        response = requests.get(
            f"{self.base_url}/reports/files.xlsx",
            headers=self._headers(), timeout=60,
        )
        self._raise(response)
        return response.content
