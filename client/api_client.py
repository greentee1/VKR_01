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
    """Создаёт резервную копию через защищённый API."""

    if not self.token:
        raise RuntimeError(
            "Токен отсутствует. Выйди из системы и авторизуйся заново."
        )

    headers = {
        "Authorization": f"Bearer {self.token}"
    }

    response = requests.post(
        f"{self.base_url}/backup/create",
        headers=headers,
        timeout=360,
    )

    if response.status_code in (401, 403):
        try:
            detail = response.json().get("detail", "Нет данных авторизации")
        except ValueError:
            detail = response.text or "Нет данных авторизации"

        raise RuntimeError(
            f"Сервер отклонил авторизацию ({response.status_code}): {detail}. "
            "Выйди из системы и войди заново."
        )

    response.raise_for_status()
    return response.json()
