public class Formatter {
    public String format(int value) {
        return "int:" + value;
    }

    public String format(String value) {
        return "string:" + value;
    }

    public String format(int left, int right) {
        return "pair:" + left + "," + right;
    }
}
