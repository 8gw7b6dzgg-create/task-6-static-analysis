import re
import shutil
import subprocess  # nosec B404
from ipaddress import ip_address

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str):
        self.connection_uri = url

    def _post(
        self, path: str, payload: dict[str, str | int | float]
    ) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}", json=payload, timeout=10
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except (requests.ConnectionError, requests.Timeout) as exc:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(exc))
        except requests.RequestException as exc:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(exc))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )

    @staticmethod
    def _ping_address(host: str) -> str | None:
        try:
            return str(ip_address(host))
        except ValueError:
            if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host):
                return host
            return None

    def ping(self, host: str, retry_count: int) -> bool:
        address = self._ping_address(host)
        executable = shutil.which("ping")
        if address is None or executable is None:
            return False
        for _ in range(max(1, retry_count)):
            if self._ping_once(executable, address):
                return True
        return False

    @staticmethod
    def _ping_once(executable: str, address: str) -> bool:
        try:
            result = subprocess.run(  # nosec B603
                [executable, "-c", "1", address], check=False, timeout=5
            )
            return result.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False
