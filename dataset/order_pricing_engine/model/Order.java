package orderpricing.model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Order {
    private final List<OrderLine> lines = new ArrayList<>();

    public void addLine(OrderLine line) {
        if (line == null) {
            throw new IllegalArgumentException("Line must not be null");
        }
        lines.add(line);
    }

    public List<OrderLine> getLines() {
        return Collections.unmodifiableList(lines);
    }

    public int getLineCount() {
        return lines.size();
    }

    public int getTotalCents() {
        int total = 0;
        for (OrderLine line : lines) {
            total += line.getTotalCents();
        }
        return total;
    }
}
