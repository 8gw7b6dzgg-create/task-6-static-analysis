from unittest.mock import Mock

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager


def test_zero_session_is_forwarded_to_logout():
    auth = Mock()
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, 0)
    auth.logout.return_value = OperationResponse(OperationResponse.SUCCEED)
    manager = AccountManager(auth, Mock())
    account = manager.register("student", "example")
    assert account is not None
    assert account.get_active_session() == 0
    assert manager.logout(account)
    auth.logout.assert_called_once_with("student", 0)
