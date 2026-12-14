from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse as R


class AccountManager:
    _transport_errors = {R.CONNECTION_ERROR, R.UNDEFINED_ERROR}
    _login_errors = _transport_errors | {R.NO_USER_INCORRECT_PASSWORD, R.ALREADY_LOGGED}
    _logout_errors = _transport_errors | {R.NOT_LOGGED, R.INCORRECT_SESSION}

    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(R(R.ALREADY_INITIATED))
        if auth_source is None or data_source is None:
            raise OperationException(R(R.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(login, password, registering=True)

    def login(self, login: str | None, password: str | None) -> Account | None:
        return self._authenticate(login, password, registering=False)

    def _authenticate(
        self, login: str | None, password: str | None, *, registering: bool
    ) -> Account | None:
        if not login or not password:
            self._record(R(R.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self._record(self._existing_session(active_account, registering))
                return None

            hashed = self.get_encoded_password(password)
            if hashed is None:
                self._record(R(R.NULL_ARGUMENT))
                return None
            return self._finish_authentication(login, hashed, registering)

    def _finish_authentication(
        self, login: str, password: str, registering: bool
    ) -> Account | None:
        authenticate = self.call_register if registering else self.call_login
        response = authenticate(login, password)
        if response.code == R.SUCCEED and isinstance(response.body, Account):
            self.active_accounts[login] = response.body
            return response.body

        errors = self._transport_errors | {R.INCORRECT_RESPONSE, R.ALREADY_LOGGED}
        if not registering:
            errors = errors | self._login_errors
        self._record(self._expected_response(response, errors))
        return None

    @staticmethod
    def _existing_session(account: Account, registering: bool) -> R:
        if registering:
            return R(R.ALREADY_INITIATED)
        return R(R.ALREADY_LOGGED, account.active_session)

    @staticmethod
    def _expected_response(response: R, codes: set[int]) -> R:
        if response.code in codes:
            return response
        return R(R.INCORRECT_RESPONSE, response)

    def _auth_source(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise OperationException(R(R.NULL_ARGUMENT))
        return self.server_auth_data

    def call_register(self, login: str, password: str) -> R:
        response = self._auth_source().register(login, password)
        errors = self._transport_errors | {R.ALREADY_INITIATED}
        if response.code == R.SUCCEED and not response.body:
            return R(R.INCORRECT_RESPONSE, response)
        return self._account_response(login, response, errors)

    def call_login(self, login: str, password: str) -> R:
        response = self._auth_source().login(login, password)
        return self._account_response(login, response, self._login_errors)

    def _account_response(self, login: str, response: R, errors: set[int]) -> R:
        if response.code == R.SUCCEED and isinstance(response.body, int):
            account = Account(login)
            account.active_session = response.body
            account.init_data_storage(self.server_accounts_data)
            return R(R.SUCCEED, account)
        return self._expected_response(response, errors)

    def call_logout(self, account: Account) -> R:
        session = account.get_active_session()
        if not session:
            return R(R.NOT_LOGGED)
        response = self._auth_source().logout(account.get_login(), session)
        return self._expected_response(response, self._logout_errors | {R.SUCCEED})

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._record(R(R.NULL_ARGUMENT))
            return False
        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is None:
                self._record(R(R.NOT_LOGGED))
                return False
            response = self.call_logout(active_account)
            if response.code == R.SUCCEED:
                del self.active_accounts[login]
                return True
            self._record(response)
            return False

    def _record(self, response: R) -> None:
        self.register_exception(OperationException(response))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
