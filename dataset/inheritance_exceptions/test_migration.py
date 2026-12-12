import pytest

from bank_account import BankAccount
from insufficient_funds_exception import InsufficientFundsException
from savings_account import SavingsAccount


def test_savings_account_inherits_bank_account() -> None:
    assert isinstance(SavingsAccount(100), BankAccount)


def test_interest_uses_integer_arithmetic() -> None:
    account = SavingsAccount(105)
    account.apply_interest(10)
    assert account.get_balance() == 115


def test_withdraw_raises_custom_exception() -> None:
    account = SavingsAccount(50)
    with pytest.raises(InsufficientFundsException, match="Insufficient funds"):
        account.withdraw(51)


def test_negative_amount_raises_value_error() -> None:
    account = SavingsAccount(50)
    with pytest.raises(ValueError, match="negative"):
        account.withdraw(-1)
