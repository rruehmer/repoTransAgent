package orderpricing.discount;

public class PercentageDiscount implements DiscountPolicy {
    private final int percent;

    public PercentageDiscount(int percent) {
        if (percent < 0 || percent > 100) {
            throw new InvalidDiscountException("Percent must be between 0 and 100");
        }
        this.percent = percent;
    }

    @Override
    public int apply(int amountCents) {
        if (amountCents < 0) {
            throw new InvalidDiscountException("Amount must not be negative");
        }
        return (int) Math.round(amountCents * percent / 100.0);
    }

    public int getPercent() {
        return percent;
    }
}
