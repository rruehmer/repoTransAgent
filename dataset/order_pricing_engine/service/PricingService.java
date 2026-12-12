package orderpricing.service;

import java.util.List;
import java.util.Optional;

import orderpricing.discount.DiscountPolicy;
import orderpricing.model.Order;

public class PricingService {
    public int price(Order order) {
        return price(order, Optional.empty());
    }

    public int price(Order order, Optional<DiscountPolicy> policy) {
        if (order == null) {
            throw new IllegalArgumentException("Order must not be null");
        }
        int amount = order.getTotalCents();
        return policy.orElse(amount -> amount).apply(amount);
    }

    public int price(Order order, List<DiscountPolicy> policies) {
        if (order == null) {
            throw new IllegalArgumentException("Order must not be null");
        }
        if (policies == null) {
            throw new IllegalArgumentException("Policies must not be null");
        }
        int amount = order.getTotalCents();
        for (DiscountPolicy policy : policies) {
            if (policy == null) {
                throw new IllegalArgumentException("Policy must not be null");
            }
            amount = policy.apply(amount);
        }
        return amount;
    }
}
