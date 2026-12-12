public class SavingsAccount extends BankAccount {
    public SavingsAccount(int initialBalance) {
        super(initialBalance);
    }

    public void applyInterest(int percent) {
        if (percent < 0) {
            throw new IllegalArgumentException("Percent must not be negative");
        }
        int interest = getBalance() * percent / 100;
        deposit(interest);
    }
}
