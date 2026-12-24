#!/usr/bin/env python3
"""Generate coding.jsonl: Java programming lessons (complete runnable programs).

Every Java lesson is a self-contained program with a `public class Main`
(or similarly named) and a demo `main`, so each snippet compiles with
`javac` and runs with `java` as-is. Lessons join the existing python_lessons
pool in train_llm.py (no pool/share changes).

Run:  python3 tools/gen_coding.py
"""
import json

OUT = "coding.jsonl"
L = []


def add(q, a):
    L.append((q.strip(), a.strip()))


add("Write a Java Hello World program and how to run it.", r'''```java
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
```

Java is compiled, not interpreted line-by-line: save the code in `Main.java` (the file name must match the public class), then run:

```text
javac Main.java
java Main
```

`javac` produces `Main.class` bytecode; the JVM runs it. Every Java program starts at `public static void main(String[] args)`.''')

add("Explain Java primitive data types with examples.", r'''```java
public class Main {
    public static void main(String[] args) {
        int age = 20;
        double price = 499.50;
        char grade = 'A';
        boolean passed = true;
        long population = 1_400_000_000L;

        System.out.println("age=" + age);
        System.out.println("price=" + price);
        System.out.println("grade=" + grade);
        System.out.println("passed=" + passed);
        System.out.println("population=" + population);
    }
}
```

Primitives (`int`, `double`, `char`, `boolean`, `long`, `float`, `short`, `byte`) store values directly and have fixed sizes. `String` is a class, not a primitive. Underscores in numeric literals (`1_400_000_000L`) are just readability separators.''')

add("Write Java code for if-else grading.", r'''```java
public class Main {
    static String gradeFor(int marks) {
        if (marks >= 90) return "A";
        if (marks >= 75) return "B";
        if (marks >= 60) return "C";
        if (marks >= 40) return "D";
        return "F";
    }

    public static void main(String[] args) {
        for (int m : new int[]{95, 82, 63, 41, 20}) {
            System.out.println(m + " -> " + gradeFor(m));
        }
    }
}
```

Output: `95 -> A`, `82 -> B`, `63 -> C`, `41 -> D`, `20 -> F`. Ordered `if` checks work like a ladder: the first true branch wins, so test from the highest threshold down.''')

add("Write Java code using a switch statement for days.", r'''```java
public class Main {
    public static void main(String[] args) {
        String[] days = {"Monday", "Tuesday", "Saturday"};
        for (String day : days) {
            String kind = switch (day) {
                case "Saturday", "Sunday" -> "weekend";
                default -> "weekday";
            };
            System.out.println(day + ": " + kind);
        }
    }
}
```

The arrow `switch` (Java 14+) is an expression: it produces a value and needs no `break`. Comma labels group cases. For plain statements without a result, the classic `switch { case X: ... break; }` form still works everywhere.''')

add("Write Java loops: for, while and for-each examples.", r'''```java
public class Main {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 1; i <= 100; i++) {
            sum += i;
        }
        System.out.println("sum 1..100 = " + sum);  // 5050

        int n = 5;
        while (n > 0) {
            System.out.print(n + " ");
            n--;
        }
        System.out.println();

        int[] marks = {80, 90, 70};
        for (int m : marks) {          // for-each: no index needed
            System.out.print(m + " ");
        }
        System.out.println();
    }
}
```

Use `for` when you know the count, `while` when the condition decides, and for-each (`for (int m : marks)`) when you only need values. For-each cannot modify during traversal.''')

add("Write Java methods and method overloading.", r'''```java
public class Main {
    static int add(int a, int b) {
        return a + b;
    }

    static double add(double a, double b) {
        return a + b;
    }

    static int max(int a, int b) {
        return a > b ? a : b;
    }

    public static void main(String[] args) {
        System.out.println(add(2, 3));        // 5
        System.out.println(add(2.5, 3.5));    // 6.0
        System.out.println(max(10, 4));       // 10
    }
}
```

Overloading = same name, different parameter types/count. The compiler picks by the arguments you pass. Methods are `static` here so `main` can call them without an object; instance methods belong to objects (see classes).''')

add("Write a Java BankAccount class with encapsulation.", r'''```java
class BankAccount {
    private final String owner;
    private int balance;

    BankAccount(String owner, int balance) {
        if (balance < 0) throw new IllegalArgumentException("balance < 0");
        this.owner = owner;
        this.balance = balance;
    }

    void deposit(int amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount <= 0");
        balance += amount;
    }

    boolean withdraw(int amount) {
        if (amount <= 0 || amount > balance) return false;
        balance -= amount;
        return true;
    }

    int getBalance() { return balance; }

    public String toString() {
        return owner + ": " + balance;
    }
}

public class Main {
    public static void main(String[] args) {
        BankAccount acc = new BankAccount("Ilhan", 500);
        acc.deposit(250);
        System.out.println(acc.withdraw(100));  // true
        System.out.println(acc);                 // Ilhan: 650
    }
}
```

Fields are `private` so invariants (balance never negative) cannot be broken from outside. `final` marks owner as set-once. This is proper encapsulation: hide state, expose validated operations.''')

add("Write Java inheritance with method overriding.", r'''```java
class Animal {
    void speak() {
        System.out.println("Some sound");
    }
}

class Dog extends Animal {
    @Override
    void speak() {
        System.out.println("Woof");
    }
}

public class Main {
    public static void main(String[] args) {
        Animal a = new Animal();
        Animal d = new Dog();   // reference type Animal, object type Dog
        a.speak();              // Some sound
        d.speak();              // Woof (overridden method runs)
    }
}
```

`extends` inherits fields/methods; `@Override` marks a deliberate replacement (the compiler verifies it). Declaring `Animal d = new Dog()` is polymorphism: the runtime object type decides which method executes.''')

add("Write Java code with an interface and implementations.", r'''```java
interface Drawable {
    double area();
    default String kind() { return "shape"; }  // default method (Java 8+)
}

class Circle implements Drawable {
    private final double r;
    Circle(double r) { this.r = r; }
    public double area() { return Math.PI * r * r; }
}

class Square implements Drawable {
    private final double side;
    Square(double side) { this.side = side; }
    public double area() { return side * side; }
}

public class Main {
    public static void main(String[] args) {
        Drawable[] shapes = {new Circle(3), new Square(4)};
        for (Drawable s : shapes) {
            System.out.printf("%s area=%.2f%n", s.kind(), s.area());
        }
    }
}
```

An interface is a contract: implementers must provide `area()`. A `default` method ships a ready implementation. Interfaces define *what*, classes define *how* - program to the interface.''')

add("Write Java code using ArrayList.", r'''```java
import java.util.ArrayList;
import java.util.Arrays;

public class Main {
    public static void main(String[] args) {
        ArrayList<String> names = new ArrayList<>(Arrays.asList("Chen", "Asha", "Bilal"));
        names.add("Diya");
        names.remove("Bilal");
        System.out.println(names);                 // [Chen, Asha, Diya]
        System.out.println(names.contains("Asha")); // true
        System.out.println("size=" + names.size()); // 3
        for (String n : names) {
            System.out.println("hi " + n);
        }
    }
}
```

`ArrayList` resizes automatically, unlike arrays. Prefer it for variable-length lists. It stores objects only - for `int` values use `ArrayList<Integer>` (autoboxing) or a plain `int[]` for primitive speed.''')

add("Write Java code to count word frequency with HashMap.", r'''```java
import java.util.HashMap;

public class Main {
    public static void main(String[] args) {
        String[] words = {"a", "b", "a", "c", "b", "a"};
        HashMap<String, Integer> counts = new HashMap<>();
        for (String w : words) {
            counts.merge(w, 1, Integer::sum);
        }
        System.out.println(counts);  // {a=3, b=2, c=1}
    }
}
```

`HashMap.merge(key, 1, Integer::sum)` increments or inserts in one line (no `containsKey` dance). Average lookup is O(1). For sorted output use `TreeMap`; for guaranteed insertion order use `LinkedHashMap`.''')

add("Write Java code to find duplicates with HashSet.", r'''```java
import java.util.HashSet;

public class Main {
    static boolean hasDuplicate(int[] nums) {
        HashSet<Integer> seen = new HashSet<>();
        for (int n : nums) {
            if (!seen.add(n)) {  // add returns false if already present
                return true;
            }
        }
        return false;
    }

    public static void main(String[] args) {
        System.out.println(hasDuplicate(new int[]{1, 2, 3, 2}));  // true
        System.out.println(hasDuplicate(new int[]{1, 2, 3}));     // false
    }
}
```

`HashSet.add` returns `false` when the element exists - a neat one-pass duplicate check: O(n) time, O(n) space, versus O(n^2) nested loops.''')

add("Write Java exception handling with try-catch.", r'''```java
public class Main {
    static double divide(int a, int b) {
        return (double) a / b;
    }

    public static void main(String[] args) {
        try {
            System.out.println(divide(10, 0));
        } catch (ArithmeticException e) {
            System.out.println("cannot divide by zero");
        }

        try {
            int n = Integer.parseInt("abc");
            System.out.println(n);
        } catch (NumberFormatException e) {
            System.out.println("not a number: " + e.getMessage());
        } finally {
            System.out.println("cleanup done");
        }
    }
}
```

Catch specific exceptions, never bare `Exception` unless you rethrow. `finally` always runs (close files/streams there or use try-with-resources). `(double) a` forces floating division instead of integer truncation.''')

add("Write Java generics with a Box class.", r'''```java
class Box<T> {
    private T value;
    void set(T value) { this.value = value; }
    T get() { return value; }
}

public class Main {
    public static void main(String[] args) {
        Box<String> textBox = new Box<>();
        textBox.set("Ilyan");
        System.out.println(textBox.get());

        Box<Integer> numBox = new Box<>();
        numBox.set(42);
        System.out.println(numBox.get() + 1);  // 43
    }
}
```

Generics (`<T>`) make one class type-safe for any type: `Box<String>` will not compile if you try to store an `int`. Without generics you would deal in raw `Object` and unsafe casts everywhere.''')

add("Write Java streams and lambdas to filter and map a list.", r'''```java
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<Integer> nums = List.of(1, 2, 3, 4, 5, 6);

        List<Integer> evens = nums.stream()
            .filter(n -> n % 2 == 0)
            .map(n -> n * n)
            .toList();

        System.out.println(evens);  // [4, 16, 36]

        double avg = nums.stream()
            .mapToInt(Integer::intValue)
            .average()
            .orElse(0);
        System.out.println(avg);  // 3.5
    }
}
```

Streams process collections declaratively: `filter` keeps, `map` transforms, a terminal op (`toList`, `average`) produces the result. Lambdas `n -> n * n` are anonymous functions. Streams do not modify the source list.''')

add("Write Java code with an enum for days of the week.", r'''```java
enum Day {
    MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY;

    boolean isWeekend() {
        return this == SATURDAY || this == SUNDAY;
    }
}

public class Main {
    public static void main(String[] args) {
        for (Day d : Day.values()) {
            System.out.println(d + (d.isWeekend() ? " (weekend)" : ""));
        }
    }
}
```

Enums are type-safe constant sets with methods - far better than magic strings or int constants. `values()` lists them all in declaration order; each constant is a singleton object.''')

add("Write Java records and compare objects.", r'''```java
record Point(int x, int y) {
    double distance() {
        return Math.hypot(x, y);
    }
}

public class Main {
    public static void main(String[] args) {
        Point p = new Point(3, 4);
        System.out.println(p);            // Point[x=3, y=4]
        System.out.println(p.x());        // 3 (accessor, no getX)
        System.out.println(p.distance()); // 5.0
        System.out.println(new Point(3, 4).equals(p));  // true
    }
}
```

A `record` (Java 16+) is a final data carrier: compiler generates constructor, accessors, `equals`/`hashCode`/`toString`. Use records for plain data; use regular classes when you need mutable state or inheritance.''')

add("Write Java abstract class with subclasses.", r'''```java
abstract class Shape {
    abstract double area();
    String kind() { return getClass().getSimpleName(); }
}

class Triangle extends Shape {
    private final double base, height;
    Triangle(double base, double height) { this.base = base; this.height = height; }
    double area() { return base * height / 2; }
}

public class Main {
    public static void main(String[] args) {
        Shape t = new Triangle(10, 5);
        System.out.println(t.kind() + " area=" + t.area());  // Triangle area=25.0
    }
}
```

An `abstract` class cannot be instantiated but can hold state, constructors and shared methods. Use it when implementations share data/logic; use an `interface` when they only share a contract. A class extends one class but implements many interfaces.''')

add("Write Java code with 2D arrays (matrix sum).", r'''```java
public class Main {
    public static void main(String[] args) {
        int[][] matrix = {
            {1, 2, 3},
            {4, 5, 6},
            {7, 8, 9}
        };
        int total = 0;
        for (int[] row : matrix) {
            for (int value : row) {
                total += value;
            }
        }
        System.out.println("total=" + total);  // 45
        System.out.println("cell[1][2]=" + matrix[1][2]);  // 6
    }
}
```

Java 2D arrays are arrays of arrays (`matrix[row][col]`) - rows can even have different lengths. Indexing out of range throws `ArrayIndexOutOfBoundsException`. For real matrix work, libraries beat hand loops.''')

add("Write Java String examples: split, join and reverse with StringBuilder.", r'''```java
public class Main {
    public static void main(String[] args) {
        String sentence = "  I love Java programming  ";
        String trimmed = sentence.trim();
        String[] words = trimmed.split(" ");
        System.out.println(String.join("-", words));  // I-love-Java-programming

        StringBuilder sb = new StringBuilder("Ilyan");
        System.out.println(sb.reverse());  // naylI
        System.out.println("java".equalsIgnoreCase("JAVA"));  // true
        System.out.println("hello".length());  // 5
    }
}
```

`String` is immutable - every operation creates a new object. Building strings in loops belongs in `StringBuilder` (mutable, efficient). Compare strings with `.equals`, never `==` (that compares references).''')

add("Write Java code for binary search with Arrays.binarySearch.", r'''```java
import java.util.Arrays;

public class Main {
    public static void main(String[] args) {
        int[] nums = {2, 5, 8, 12, 16, 23, 38};
        int idx = Arrays.binarySearch(nums, 16);
        System.out.println("index of 16 = " + idx);  // 4

        int missing = Arrays.binarySearch(nums, 10);
        System.out.println("index of 10 = " + missing);  // -5 insertion point encoded
    }
}
```

`binarySearch` requires a sorted array. Found: returns index >= 0. Not found: returns `-(insertionPoint) - 1` (here -5 means insert at index 4 to keep order). Knowing the negative encoding is a classic interview trap.''')

add("Write Java code to sort with a comparator lambda.", r'''```java
import java.util.Arrays;
import java.util.List;
import java.util.ArrayList;
import java.util.Comparator;

public class Main {
    public static void main(String[] args) {
        List<String> words = new ArrayList<>(List.of("banana", "kiwi", "apple", "fig"));
        words.sort(Comparator.comparingInt(String::length).thenComparing(Comparator.naturalOrder()));
        System.out.println(words);  // [fig, kiwi, apple, banana]

        int[] numbers = {5, 2, 9, 1};
        Arrays.sort(numbers);
        System.out.println(Arrays.toString(numbers));  // [1, 2, 5, 9]
    }
}
```

Sort by length, ties alphabetical: `comparingInt(...).thenComparing(...)` chains tie-breakers cleanly. `Comparator` objects make ordering explicit and reusable instead of hard-coding it into the class.''')

add("Write Java code to read and write files with Files API.", r'''```java
import java.nio.file.Files;
import java.nio.file.Path;

public class Main {
    public static void main(String[] args) throws Exception {
        Path path = Path.of("notes.txt");
        Files.writeString(path, "first line\\nsecond line\\n");

        String text = Files.readString(path);
        System.out.print(text);
        System.out.println("lines=" + text.lines().count());
    }
}
```

`Files.writeString/readString` (Java 11+) handle whole-file IO in one call. `main throws Exception` is fine for demos; production code catches `IOException` specifically and uses try-with-resources for streams.''')

add("Write Java code using Scanner on a fixed string.", r'''```java
import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner("Asha 95 Bilal 88");
        while (sc.hasNext()) {
            String name = sc.next();
            int mark = sc.nextInt();
            System.out.println(name + ": " + mark);
        }
        sc.close();
    }
}
```

Scanner reads tokens by type: `next()` (next word), `nextInt()`, `nextDouble()`, and `nextLine()` (rest of line - the classic pitfall after `nextInt`). With real keyboard input you would pass `System.in` instead of a string. Always close it.''')

add("Write Java encapsulation with getters and setters that validate.", r'''```java
class Person {
    private String name;
    private int age;

    void setName(String name) {
        if (name == null || name.isBlank()) throw new IllegalArgumentException("empty name");
        this.name = name;
    }

    void setAge(int age) {
        if (age < 0 || age > 150) throw new IllegalArgumentException("bad age: " + age);
        this.age = age;
    }

    String getName() { return name; }
    int getAge() { return age; }
}

public class Main {
    public static void main(String[] args) {
        Person p = new Person();
        p.setName("Chen");
        p.setAge(30);
        System.out.println(p.getName() + ", " + p.getAge());  // Chen, 30
        try {
            p.setAge(-5);
        } catch (IllegalArgumentException e) {
            System.out.println("rejected: " + e.getMessage());
        }
    }
}
```

Setters are the right place for validation: `this.age` assignment goes through one checked gate. Private fields + public accessors = invariants that cannot be bypassed. Records cover most simple cases now.''')

add("Write Java code demonstrating static members and final constants.", r'''```java
class Counter {
    static int totalCreated = 0;      // shared by all instances
    final String id;                  // set once in constructor

    Counter(String id) {
        this.id = id;
        totalCreated++;
    }
}

public class Main {
    static final int MAX_ITEMS = 100;  // compile-time constant

    public static void main(String[] args) {
        new Counter("a");
        new Counter("b");
        new Counter("c");
        System.out.println("created=" + Counter.totalCreated);  // 3
        System.out.println("max=" + MAX_ITEMS);                  // 100
    }
}
```

`static` belongs to the class, not each object - one shared counter. `final` on a field means assign-once; on a class it forbids extension; on a method it forbids overriding. Constants are `static final` by convention.''')

add("Write Java code with a custom checked exception.", r'''```java
class InvalidAgeException extends Exception {
    InvalidAgeException(String message) {
        super(message);
    }
}

public class Main {
    static void checkAge(int age) throws InvalidAgeException {
        if (age < 0 || age > 150) {
            throw new InvalidAgeException("age out of range: " + age);
        }
        System.out.println("age ok: " + age);
    }

    public static void main(String[] args) {
        try {
            checkAge(25);
            checkAge(-3);
        } catch (InvalidAgeException e) {
            System.out.println("caught: " + e.getMessage());
        }
    }
}
```

Extending `Exception` makes a *checked* exception: the compiler forces callers to handle or declare it (`throws`). Extending `RuntimeException` makes it unchecked (bugs like NPE). Checked = recoverable external problems; unchecked = programming errors.''')

add("Write Java code to sort objects with Comparable.", r'''```java
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

class Student implements Comparable<Student> {
    final String name;
    final int marks;

    Student(String name, int marks) { this.name = name; this.marks = marks; }

    public int compareTo(Student other) {
        return Integer.compare(this.marks, other.marks);  // ascending by marks
    }

    public String toString() { return name + "(" + marks + ")"; }
}

public class Main {
    public static void main(String[] args) {
        List<Student> students = new ArrayList<>(List.of(
            new Student("Asha", 90), new Student("Bilal", 75), new Student("Chen", 82)
        ));
        Collections.sort(students);
        System.out.println(students);  // [Bilal(75), Chen(82), Asha(90)]
    }
}
```

`Comparable` defines an object's *natural* ordering; `Comparator` (previous lesson) defines external/alternative orderings. Return negative/zero/positive - and use `Integer.compare`, never subtraction, to avoid overflow bugs.''')

add("Write Java code using Optional to avoid NullPointerException.", r'''```java
import java.util.Optional;

public class Main {
    static Optional<String> findName(int id) {
        return id == 1 ? Optional.of("Asha") : Optional.empty();
    }

    public static void main(String[] args) {
        System.out.println(findName(1).orElse("unknown"));  // Asha
        System.out.println(findName(9).orElse("unknown"));  // unknown
        System.out.println(findName(1).map(String::toUpperCase).orElse("?"));  // ASHA
    }
}
```

`Optional` makes 'may be absent' part of the type, forcing callers to think about the empty case instead of crashing on `null`. Never return `null` collections/Optionals; never use `Optional` for fields/parameters - it is a return-type tool.''')

add("Write Java code for recursion (factorial).", r'''```java
public class Main {
    static long factorial(int n) {
        if (n < 0) throw new IllegalArgumentException("n < 0");
        if (n <= 1) return 1;              // base case
        return n * factorial(n - 1);       // smaller problem
    }

    public static void main(String[] args) {
        System.out.println(factorial(5));   // 120
        System.out.println(factorial(0));   // 1
    }
}
```

Every recursion needs a base case and a step that moves toward it. Deep recursion overflows the call stack (`StackOverflowError`) - convert to a loop or tail form when depth can grow large. `factorial(21)` overflows `long` too.''')

add("Write Java code testing results with assert in main.", r'''```java
public class Main {
    static int add(int a, int b) { return a + b; }

    static void check(boolean condition, String label) {
        if (!condition) throw new AssertionError("FAILED: " + label);
        System.out.println("ok: " + label);
    }

    public static void main(String[] args) {
        check(add(2, 3) == 5, "2+3=5");
        check(add(-1, 1) == 0, "edge zero");
        System.out.println("all tests passed");
    }
}
```

Run with assertions enabled (`java -ea Main`) if you use the `assert` keyword; explicit `check` helpers (above) always run. Real projects use JUnit 5 (`@Test`, `assertEquals`) - same idea, better reporting. Test normal cases *and* edges.''')

add("Explain Java packages and imports with an example.", r'''```java
import java.util.ArrayList;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<String> tools = new ArrayList<>();
        tools.add("javac");
        tools.add("java");
        System.out.println(tools);
    }
}
```

A `package` (declared at the top of your own files, e.g. `package com.ilyan.app;`) namespaces classes so names cannot collide. `import` brings a fully-qualified class (`java.util.ArrayList`) under its short name. Wildcard `import java.util.*;` works but hurts readability in large codebases - prefer explicit imports. The folder structure must mirror the package.''')

add("What is the difference between Java and Python?", r'''Key differences:

- **Typing**: Java is statically typed (types checked at compile time); Python is dynamically typed (checked at runtime).
- **Execution**: Java compiles to bytecode on the JVM (`javac` -> `.class` -> `java`); Python compiles to bytecode run by the CPython VM from source.
- **Syntax**: Java needs braces, semicolons and a `main` method; Python uses indentation and runs top-to-bottom statements.
- **Speed**: JIT-compiled Java is usually faster for long-running CPU work; Python wins on development speed and has C-accelerated libraries (numpy) for numeric work.
- **Classes**: both are object-oriented, but Java forbids top-level functions - everything lives in a class.

```java
// Java: everything is inside a class
public class Main {
    public static void main(String[] args) {
        System.out.println("hi from java");
    }
}
```

Neither is universally 'better': Java dominates large enterprise/Android systems, Python dominates scripting, data and AI. Strong programmers pick per problem.''')

add("Write Java code using var and switch expressions (modern Java).", r'''```java
import java.util.ArrayList;

public class Main {
    public static void main(String[] args) {
        var names = new ArrayList<String>();  // inferred ArrayList<String>
        names.add("Asha");

        int score = 85;
        String band = switch (score / 10) {
            case 10, 9 -> "A";
            case 8, 7 -> "B";
            case 6, 5 -> "C";
            default -> "F";
        };
        System.out.println(names + " band=" + band);  // [Asha] band=B
    }
}
```

`var` (Java 10+) infers the type from the initializer - it is *not* dynamic typing; the type is still fixed at compile time. Switch expressions (Java 14+) return values with `->` and no fall-through bugs. Use them where they make code shorter and safer.''')

add("Write Java code for bitwise operations.", r'''```java
public class Main {
    public static void main(String[] args) {
        int a = 12;  // 1100
        int b = 10;  // 1010
        System.out.println(a & b);   // 8   (1000)
        System.out.println(a | b);   // 14  (1110)
        System.out.println(a ^ b);   // 6   (0110)
        System.out.println(~a);      // -13 (two's complement flip)
        System.out.println(a << 1);  // 24  (left shift = multiply by 2)
        System.out.println(a >> 1);  // 6   (right shift = divide by 2)
    }
}
```

`& | ^ ~` work bit by bit; `<<`/`>>` shift bits (fast multiply/divide by powers of two). Uses: permission flags, bitsets, low-level algorithms. Normal business code rarely needs them, but interviews love them.''')

add("How do I structure a Java project with Maven?", r'''Standard Maven layout:

```text
myapp/
  pom.xml
  src/main/java/com/example/Main.java
  src/test/java/com/example/MainTest.java
```

`pom.xml` declares the project and dependencies:

```xml
<project>
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>myapp</artifactId>
  <version>1.0</version>
  <properties>
    <maven.compiler.source>21</maven.compiler.source>
  </properties>
</project>
```

Build/run/test with `mvn compile`, `mvn test`, `mvn package`. Maven downloads dependencies (jars) automatically into `~/.m2`. Gradle is the main alternative - same layout idea, Groovy/Kotlin build scripts. Tests live in `src/test` and mirror the main packages.''')

add("Write Java code to handle command-line arguments.", r'''```java
public class Main {
    public static void main(String[] args) {
        if (args.length == 0) {
            System.out.println("usage: java Main <name> [score]");
            return;
        }
        String name = args[0];
        int score = 0;
        if (args.length > 1) {
            try {
                score = Integer.parseInt(args[1]);
            } catch (NumberFormatException e) {
                System.out.println("score must be a number");
                return;
            }
        }
        System.out.println(name + " scored " + score);
    }
}
```

Run: `java Main Asha 95` prints `Asha scored 95`. `args` is a `String[]`; always check `length` first. Parsing numbers can throw `NumberFormatException`, so validate. For real CLIs use a library like Picocli.''')

with open(OUT, "w", encoding="utf-8") as f:
    seen = set()
    count = 0
    for q, a in L:
        if (q, a) in seen:
            continue
        seen.add((q, a))
        f.write(json.dumps({"user": q, "assistant": a}, ensure_ascii=False) + "\n")
        count += 1
print(f"wrote {count} Java coding lessons to {OUT}")
