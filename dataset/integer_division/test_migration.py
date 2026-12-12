from average_calculator import AverageCalculator


def test_positive_integer_division() -> None:
    assert AverageCalculator().average(5, 0) == 2


def test_negative_integer_division_truncates_toward_zero() -> None:
    assert AverageCalculator().average(-5, 0) == -2


def test_average_uses_integer_arithmetic() -> None:
    assert AverageCalculator().average(7, 8) == 7
