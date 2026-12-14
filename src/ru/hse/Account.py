from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        return self._balance_operation("withdraw", amount)

    def deposit(self, amount: float) -> OperationResponse:
        return self._balance_operation("deposit", amount)

    def get_balance(self) -> OperationResponse:
        return self._balance_operation("get_balance")

    def _balance_operation(
        self, operation: str, amount: float = 0.0
    ) -> OperationResponse:
        storage = self.storage
        session = self.active_session
        if storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        if operation == "withdraw":
            response = storage.withdraw(self.login, session, amount)
        elif operation == "deposit":
            response = storage.deposit(self.login, session, amount)
        else:
            response = storage.get_balance(self.login, session)
        return self._normalize_balance(operation, response)

    @staticmethod
    def _normalize_balance(
        operation: str, response: OperationResponse
    ) -> OperationResponse:
        code = response.code
        common = {
            OperationResponse.CONNECTION_ERROR: (
                OperationResponse.CONNECTION_ERROR_RESPONSE
            ),
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
            OperationResponse.UNDEFINED_ERROR: response,
        }
        if code in common:
            return common[code]
        if code == OperationResponse.INCORRECT_SESSION and operation != "deposit":
            return OperationResponse.INCORRECT_SESSION_RESPONSE
        balance_codes = {OperationResponse.SUCCEED}
        if operation == "withdraw":
            balance_codes.add(OperationResponse.NO_MONEY)
        if code in balance_codes and isinstance(response.body, float):
            return OperationResponse(code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource | None) -> None:
        self.storage = accounts_data
