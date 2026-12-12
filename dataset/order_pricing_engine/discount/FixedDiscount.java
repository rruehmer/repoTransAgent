package orderpricing.discount;

public class FixedDiscount implements DiscountPolicy {
    private final int discountCents;

    public FixedDiscount(int discountCents) {
        if (discountCents < 0) {
            throw new InvalidDiscountException("Discount must not be negative");
        }
        this.discountCents = discountCents;
    }

    @Override
    public int apply(int amountCents) {
        if (amountCents < 0) {
            throw new InvalidDiscountException("Amount must not be negative");
        }
        return Math.max(0, amountCents - discountCents);
    }

    public int getDiscountCents() {
        return discountCents;
    }
}
