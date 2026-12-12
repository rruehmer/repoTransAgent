public class Demo {
    public static void main(String[] args) {
        Formatter formatter = new Formatter();
        System.out.println(formatter.format(7));
        System.out.println(formatter.format("hi"));
        System.out.println(formatter.format(2, 3));
    }
}
