from formatter import Formatter


def test_single_integer_overload() -> None:
    assert Formatter().format(7) == "int:7"


def test_single_string_overload() -> None:
    assert Formatter().format("hi") == "string:hi"


def test_two_integer_overload() -> None:
    assert Formatter().format(2, 3) == "pair:2,3"
