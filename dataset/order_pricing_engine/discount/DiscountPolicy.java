package orderpricing.discount;

public interface DiscountPolicy {
    int apply(int amountCents);

    default DiscountPolicy andThen(DiscountPolicy next) {
        if (next == null) {
            throw new InvalidDiscountException("Next discount must not be null");
        }
        return amount -> next.apply(this.apply(amount));
    }

    public static class InvalidDiscountException extends IllegalArgumentException {
        public InvalidDiscountException(String message) {
            super(message);
        }
    }
}
