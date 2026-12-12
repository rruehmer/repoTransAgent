import pytest

from discount.discount_policy import DiscountPolicy, InvalidDiscountException
from discount.fixed_discount import FixedDiscount
from discount.percentage_discount import PercentageDiscount
from model.order import Order
from model.order_line import OrderLine
from service.pricing_service import PricingService


def build_order() -> Order:
    order = Order()
    order.add_line(OrderLine("A-1", 2, 125))
    order.add_line(OrderLine("B-2", 3, 50))
    return order


def test_order_aggregates_lines_and_exposes_immutable_snapshot() -> None:
    order = build_order()

    assert order.get_line_count() == 2
    assert order.get_total_cents() == 400
    assert [line.get_sku() for line in order.get_lines()] == ["A-1", "B-2"]

    with pytest.raises(TypeError):
        order.get_lines()[0] = OrderLine("C-3", 1, 10)


def test_order_line_rejects_invalid_values() -> None:
    with pytest.raises(ValueError, match="Quantity"):
        OrderLine("A", 0, 100)
    with pytest.raises(ValueError, match="Unit price"):
        OrderLine("A", 1, -1)


def test_percentage_discount_is_a_policy_and_rounds_half_up() -> None:
    policy = PercentageDiscount(50)

    assert isinstance(policy, DiscountPolicy)
    assert policy.apply(1) == 1
    assert policy.apply(3) == 2


def test_percentage_discount_rejects_out_of_range_values() -> None:
    with pytest.raises(InvalidDiscountException, match="between 0 and 100"):
        PercentageDiscount(101)


def test_fixed_discount_clamps_at_zero() -> None:
    assert FixedDiscount(25).apply(10) == 0
    assert FixedDiscount(25).apply(30) == 5


def test_fixed_discount_rejects_negative_value() -> None:
    with pytest.raises(InvalidDiscountException, match="negative"):
        FixedDiscount(-1)


def test_pricing_service_optional_policy_preserves_total() -> None:
    service = PricingService()

    assert service.price(build_order(), None) == 400
    assert service.price(build_order()) == 400


def test_pricing_service_applies_one_policy() -> None:
    assert PricingService().price(build_order(), PercentageDiscount(10)) == 360


def test_pricing_service_applies_policy_list_sequentially() -> None:
    policies = [PercentageDiscount(10), FixedDiscount(25)]

    assert PricingService().price(build_order(), policies) == 335


def test_policy_and_then_composes_from_left_to_right() -> None:
    policy = PercentageDiscount(10).and_then(FixedDiscount(5))

    assert policy.apply(100) == 85


def test_pricing_service_rejects_null_policy_in_list() -> None:
    with pytest.raises(ValueError, match="Policy"):
        PricingService().price(build_order(), [PercentageDiscount(10), None])


def test_pricing_service_rejects_null_order() -> None:
    with pytest.raises(ValueError, match="Order"):
        PricingService().price(None)


def test_empty_order_prices_as_zero() -> None:
    order = Order()

    assert PricingService().price(order) == 0
    assert PricingService().price(order, [FixedDiscount(10)]) == 0
