#!/usr/bin/env python3
"""Generate math.jsonl: arithmetic drills + concept lessons for Ilyan.

Deterministic (fixed seed) so re-running gives the same dataset.
Run from the repo root:  python3 tools/gen_math.py
"""
import json
import math
import random

random.seed(7)
rows = []
seen = set()


def add(user, assistant):
    u = user.strip()
    if not u or u in seen:
        return
    if any(ord(c) > 127 for c in u + assistant):
        return
    seen.add(u)
    rows.append({"user": u, "assistant": assistant.strip()})


def frac(n, d):
    g = math.gcd(n, d)
    n, d = n // g, d // g
    return f"{n}" if d == 1 else f"{n}/{d}"


# ---- addition / subtraction ------------------------------------------------
for _ in range(70):
    a, b = random.randint(10, 999), random.randint(10, 999)
    ask = random.choice(["What is {a} + {b}?", "What is {a} plus {b}?", "Add {a} + {b}."])
    add(ask.format(a=a, b=b), f"{a} + {b} = {a + b}")
for _ in range(50):
    a = random.randint(50, 999)
    b = random.randint(10, a - 1)
    ask = random.choice(["What is {a} - {b}?", "What is {a} minus {b}?"])
    add(ask.format(a=a, b=b), f"{a} - {b} = {a - b}")

# ---- multiplication tables and drills --------------------------------------
for a in range(2, 17):
    for b in range(2, 16):
        add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}")
        if a == b:
            add(f"What is {a} squared?", f"{a} x {a} = {a * a}")
for _ in range(40):
    a, b = random.randint(11, 99), random.randint(11, 99)
    add(random.choice(["What is {a} x {b}?", "{a} times {b}?"]).format(a=a, b=b),
        f"{a} x {b} = {a * b}")

# ---- 3-digit multiplication drills ----------------------------------------
# Small models guess on long multiplication (345 x 6 came out as 1960), so
# rehearse 3-digit x 1-digit hard, plus a slower step-by-step version.
for _ in range(260):
    a, b = random.randint(100, 999), random.randint(2, 9)
    add(random.choice(["What is {a} x {b}?", "{a} times {b}?", "Calculate {a} x {b}."]).format(a=a, b=b),
        f"{a} x {b} = {a * b}")
for _ in range(60):
    a, b = random.randint(100, 999), random.randint(11, 99)
    add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}")
for a, b in [(345, 6), (250, 4), (125, 8), (999, 9), (123, 7), (480, 5), (736, 3)]:
    add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}")
for a, b in [(345, 6), (278, 4), (512, 7), (196, 5)]:
    add(f"What is {a} x {b}? Show the steps.",
        f"{a} x {b}: {a // 100 * 100} x {b} = {(a // 100 * 100) * b}, "
        f"{a % 100} x {b} = {(a % 100) * b}, "
        f"{(a // 100 * 100) * b} + {(a % 100) * b} = {a * b}. So {a} x {b} = {a * b}.")

# ---- small-number drills (the ones a tiny model gets wrong) ----------------
# Every sum and difference up to 20, plus the full 0-12 tables. Small models
# guess on 12 + 9 and 15 - 8, so these are memorised through repetition.
for a in range(0, 21):
    for b in range(0, 21):
        add(f"What is {a} + {b}?", f"{a} + {b} = {a + b}")
        add(f"{a} plus {b}", f"{a} + {b} = {a + b}")
for a in range(0, 21):
    for b in range(0, a + 1):
        add(f"What is {a} - {b}?", f"{a} - {b} = {a - b}")
        add(f"{a} minus {b}", f"{a} - {b} = {a - b}")
for a in range(0, 13):
    for b in range(0, 13):
        add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}")

# two-digit column arithmetic
for _ in range(260):
    a, b = random.randint(10, 99), random.randint(10, 99)
    add(random.choice(["What is {a} + {b}?", "Add {a} + {b}.", "{a} + {b} = ?"]).format(a=a, b=b),
        f"{a} + {b} = {a + b}")
for _ in range(200):
    a = random.randint(20, 99)
    b = random.randint(10, a)
    add(random.choice(["What is {a} - {b}?", "Subtract {b} from {a}."]).format(a=a, b=b),
        f"{a} - {b} = {a - b}")
for a, b in [(12, 9), (7, 5), (15, 8), (9, 6), (8, 7), (13, 4), (17, 6), (11, 11)]:
    add(f"What is {a} + {b}?", f"{a} + {b} = {a + b}")

# ---- equations (one and two step) -----------------------------------------
for _ in range(180):
    a, x, b = random.randint(1, 12), random.randint(1, 20), random.randint(1, 40)
    c = a * x + b
    add(f"Solve {a}x + {b} = {c}", f"{a}x = {c} - {b} = {c - b}, so x = {(c - b) // a}")
for _ in range(120):
    a, x, b = random.randint(2, 12), random.randint(1, 20), random.randint(1, 30)
    c = a * x - b
    add(f"Solve {a}x - {b} = {c}", f"{a}x = {c} + {b} = {c + b}, so x = {(c + b) // a}")
for _ in range(120):
    a, x = random.randint(1, 50), random.randint(1, 50)
    add(f"Solve x + {a} = {a + x}", f"x = {a + x} - {a} = {x}")
for _ in range(80):
    a, x = random.randint(1, 60), random.randint(1, 30)
    add(f"Solve x - {a} = {x}", f"x = {x} + {a} = {x + a}")
for _ in range(100):
    a, x = random.randint(2, 12), random.randint(1, 15)
    add(f"Solve {a}x = {a * x}", f"x = {a * x} / {a} = {x}")
# variables on both sides: ax + b = cx + d  (x = (d - b) / (a - c))
for _ in range(120):
    a, c = random.sample(range(2, 10), 2)
    x, b = random.randint(1, 10), random.randint(1, 20)
    d = (a - c) * x + b
    if d < 1:
        continue
    add(f"Solve {a}x + {b} = {c}x + {d}",
        f"{a}x - {c}x = {d} - {b}, so {a - c}x = {d - b}, and x = {(d - b) // (a - c)}")
add("Solve 2x + 3 = 11", "2x = 11 - 3 = 8, so x = 8 / 2 = 4.")
add("Solve 3x + 2 = 11", "3x = 11 - 2 = 9, so x = 9 / 3 = 3.")
add("Solve 5x - 4 = 21", "5x = 21 + 4 = 25, so x = 25 / 5 = 5.")

# ---- division --------------------------------------------------------------
for _ in range(45):
    b = random.randint(2, 12)
    q = random.randint(2, 25)
    a = b * q
    add(random.choice(["What is {a} / {b}?", "What is {a} divided by {b}?"]).format(a=a, b=b),
        f"{a} / {b} = {q}")

# ---- squares, cubes, roots ------------------------------------------------
for n in range(2, 26):
    add(f"What is {n} squared?", f"{n} squared is {n * n}")
for n in range(2, 13):
    add(f"What is {n} cubed?", f"{n} cubed is {n ** 3}")
for n in range(2, 21):
    add(f"What is the square root of {n * n}?", f"The square root of {n * n} is {n}")

# ---- percentages, fractions, decimals --------------------------------------
for _ in range(45):
    pct = random.choice([5, 10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 80])
    base = random.choice([20, 40, 50, 60, 80, 100, 120, 150, 200, 240, 300, 400, 500, 1000])
    val = base * pct / 100
    val_s = f"{val:.0f}" if float(val).is_integer() else f"{val:.1f}"
    add(f"What is {pct}% of {base}?", f"{pct}% of {base} = {val_s}")
for n, d in [(1, 2), (1, 4), (3, 4), (1, 5), (2, 5), (1, 8), (3, 8), (1, 10), (7, 10), (1, 3), (2, 3), (1, 20)]:
    dec = n / d
    add(f"What is {n}/{d} as a decimal?", f"{n}/{d} = {dec:.4g}")
for _ in range(20):
    d1, d2 = random.choice([2, 3, 4, 5, 6, 8, 10, 12]), random.choice([2, 3, 4, 5, 6, 8, 10, 12])
    n1, n2 = random.randint(1, d1 - 1), random.randint(1, d2 - 1)
    num = n1 * d2 + n2 * d1
    den = d1 * d2
    add(f"What is {n1}/{d1} + {n2}/{d2}?", f"{n1}/{d1} + {n2}/{d2} = {frac(num, den)}")

# ---- LCM, GCD, average -----------------------------------------------------
for a in range(2, 13):
    for b in range(2, 13):
        add(f"What is the LCM of {a} and {b}?", f"LCM of {a} and {b} is {math.lcm(a, b)}")
        add(f"What is the GCD of {a} and {b}?", f"GCD of {a} and {b} is {math.gcd(a, b)}")
for _ in range(30):
    a, b = random.randint(4, 60), random.randint(4, 60)
    add(f"What is the LCM of {a} and {b}?", f"LCM of {a} and {b} is {math.lcm(a, b)}")
    add(f"What is the GCD of {a} and {b}?", f"GCD of {a} and {b} is {math.gcd(a, b)}")
add("What is the LCM of 4 and 6? Show the steps.",
    "Multiples of 4: 4, 8, 12. Multiples of 6: 6, 12. The first common one is 12, so LCM of 4 and 6 = 12.")
for _ in range(20):
    nums = [random.randint(1, 50) for _ in range(4)]
    total = sum(nums)
    avg = total / 4
    avg_s = f"{avg:.0f}" if avg.is_integer() else f"{avg:.2f}"
    add(f"What is the average of {', '.join(map(str, nums))}?",
        f"Sum = {total}, average = {total} / 4 = {avg_s}")

# ---- interest, speed, area -------------------------------------------------
for _ in range(12):
    p = random.choice([1000, 2000, 5000, 10000])
    r = random.choice([2, 4, 5, 6, 8, 10])
    t = random.choice([1, 2, 3, 4, 5])
    si = p * r * t / 100
    si_s = f"{si:.0f}" if float(si).is_integer() else f"{si:.2f}"
    add(f"What is the simple interest on {p} at {r}% for {t} years?",
        f"Simple interest = P x R x T / 100 = {p} x {r} x {t} / 100 = {si_s}")
for _ in range(12):
    s, h = random.choice([30, 40, 50, 60, 80, 100]), random.choice([2, 3, 4, 5])
    add(f"A bus travels at {s} km/h for {h} hours. What is the distance?",
        f"Distance = speed x time = {s} x {h} = {s * h} km")
    add(f"A car travels at {s} km/h for {h} hours. How far does it go?",
        f"Distance = speed x time = {s} x {h} = {s * h} km")
for _ in range(12):
    l, w = random.randint(3, 20), random.randint(3, 20)
    add(f"What is the area of a rectangle with length {l} and width {w}?",
        f"Area = length x width = {l} x {w} = {l * w}")
    add(f"What is the perimeter of a rectangle with length {l} and width {w}?",
        f"Perimeter = 2 x (length + width) = 2 x ({l} + {w}) = {2 * (l + w)}")
for r in [7, 14, 21]:
    add(f"What is the circumference of a circle with radius {r}? Use pi = 22/7.",
        f"Circumference = 2 x pi x r = 2 x 22/7 x {r} = {2 * 22 * r // 7}")
    add(f"What is the area of a circle with radius {r}? Use pi = 22/7.",
        f"Area = pi x r x r = 22/7 x {r} x {r} = {22 * r * r // 7}")

# ---- algebra ---------------------------------------------------------------
for _ in range(25):
    a = random.randint(2, 9)
    x = random.randint(1, 12)
    b = random.randint(2, 30)
    c = a * x + b
    add(f"Solve {a}x + {b} = {c}", f"{a}x = {c} - {b} = {c - b}, so x = {(c - b) // a}")
add("What is the derivative of x?", "d/dx of x is 1")
for n in range(2, 7):
    add(f"What is the derivative of x^{n}?", f"d/dx of x^{n} is {n}x^{n - 1}")
for n in range(1, 4):
    add(f"What is the integral of x^{n}?", f"Integral of x^{n} dx = x^{n + 1} / {n + 1} + C")
for _ in range(12):
    a, b = random.randint(2, 12), random.randint(2, 12)
    add(f"What is {a}% of {b}% of 100?", f"{a}% of {b}% of 100 = {a * b / 100:.2f}".rstrip("0").rstrip("."))

# ---- sequences, probability ------------------------------------------------
for start, ratio in [(2, 2), (3, 2), (1, 3), (5, 2)]:
    seq = [start * ratio ** i for i in range(4)]
    add(f"What comes next: {', '.join(map(str, seq))}?",
        f"Each term is multiplied by {ratio}, so next is {seq[-1] * ratio}")
for start, diff in [(2, 3), (5, 4), (10, 7)]:
    seq = [start + diff * i for i in range(5)]
    add(f"What comes next: {', '.join(map(str, seq))}?",
        f"Each term adds {diff}, so next is {seq[-1] + diff}")
add("A bag has 3 red and 2 blue balls. What is the probability of drawing red?",
    "Probability = 3 / (3 + 2) = 3/5 = 0.6")
add("What is the probability of getting heads on a fair coin?",
    "There are 2 outcomes and 1 is heads, so probability = 1/2 = 0.5")
add("What is 5 factorial?", "5! = 5 x 4 x 3 x 2 x 1 = 120")
add("What is 6 factorial?", "6! = 6 x 5 x 4 x 3 x 2 x 1 = 720")
add("How many ways to arrange 3 different books?", "3! = 3 x 2 x 1 = 6 ways")
add("What is 10 choose 2?", "10 choose 2 = 10 x 9 / 2 = 45")

# ---- concept lessons (English) --------------------------------------------
concepts = [
    ("What is a prime number?", "A prime number has exactly two divisors: 1 and itself. 2, 3, 5, 7 and 11 are prime; 1 and 4 are not."),
    ("What is a composite number?", "A composite number has more than two divisors. 4, 6, 8, 9 and 10 are composite."),
    ("What is an even number?", "An even number is divisible by 2 without remainder, like 2, 4, 6, 8. An odd number like 1, 3, 5 leaves remainder 1."),
    ("What is a rational number?", "A rational number can be written as p/q where p and q are integers and q is not zero. 1/2 and 0.75 are rational."),
    ("What is an irrational number?", "An irrational number cannot be written as a simple fraction. pi and the square root of 2 are irrational."),
    ("What is an integer?", "An integer is a whole number with no fractional part: ..., -2, -1, 0, 1, 2, ..."),
    ("What is place value?", "Place value is the value of a digit based on its position. In 352, 3 means 300, 5 means 50 and 2 means 2."),
    ("What is the order of operations?", "BODMAS: Brackets, Orders, Division and Multiplication, then Addition and Subtraction."),
    ("What is a variable in algebra?", "A variable is a letter that stands for an unknown number, like x in 2x + 3 = 11."),
    ("What is an expression?", "An expression is numbers and variables joined by operations, like 3x + 5. It has no equals sign."),
    ("What is an equation?", "An equation says two expressions are equal, like 3x + 5 = 11. You solve it to find the unknown."),
    ("What is a coefficient?", "A coefficient is the number multiplying a variable. In 7x, 7 is the coefficient of x."),
    ("What is a function?", "A function maps each input to exactly one output. f(x) = x + 2 gives f(3) = 5."),
    ("What is a quadratic equation?", "A quadratic equation has the form ax^2 + bx + c = 0 with a not zero. Solutions: x = (-b +- sqrt(b^2 - 4ac)) / 2a."),
    ("What is the quadratic formula?", "x = (-b +- sqrt(b^2 - 4ac)) / 2a solves ax^2 + bx + c = 0."),
    ("What is the discriminant?", "For ax^2 + bx + c = 0, the discriminant is b^2 - 4ac. Positive means two real roots, zero means one, negative means complex roots."),
    ("What is a linear equation?", "A linear equation has variables only to the first power, like y = 2x + 3. Its graph is a straight line."),
    ("What is slope?", "Slope is rise over run: (y2 - y1) / (x2 - x1). For y = mx + c, m is the slope."),
    ("What is the distance formula?", "Distance between (x1, y1) and (x2, y2) is sqrt((x2 - x1)^2 + (y2 - y1)^2)."),
    ("What is the midpoint formula?", "Midpoint of (x1, y1) and (x2, y2) is ((x1 + x2)/2, (y1 + y2)/2)."),
    ("What is Pythagoras theorem?", "In a right triangle, a^2 + b^2 = c^2 where c is the hypotenuse. Example: 3^2 + 4^2 = 5^2."),
    ("What is a right angle?", "A right angle is exactly 90 degrees. A straight line is 180 degrees and a full turn is 360 degrees."),
    ("What is an acute angle?", "An acute angle is less than 90 degrees. An obtuse angle is between 90 and 180 degrees."),
    ("What is a triangle's angle sum?", "The three angles of a triangle always add up to 180 degrees."),
    ("What is a quadrilateral's angle sum?", "The four angles of a quadrilateral add up to 360 degrees."),
    ("What is the area of a triangle?", "Area of a triangle = 1/2 x base x height."),
    ("What is the area of a circle?", "Area of a circle = pi x r x r, where r is the radius."),
    ("What is the volume of a cube?", "Volume of a cube = side x side x side = side^3."),
    ("What is the volume of a cylinder?", "Volume of a cylinder = pi x r^2 x h."),
    ("What is volume and capacity?", "Volume is the space an object takes. 1 litre = 1000 millilitres and 1 cubic metre = 1000 litres."),
    ("What is a ratio?", "A ratio compares two quantities, like 2:3. It can be simplified like a fraction."),
    ("What is a proportion?", "A proportion says two ratios are equal, like 2/4 = 1/2. Cross multiply to check."),
    ("What is a percentage?", "A percentage is a fraction out of 100. 25% = 25/100 = 0.25."),
    ("What is a decimal?", "A decimal uses place values below 1: 0.5 is five tenths, 0.25 is twenty-five hundredths."),
    ("What is absolute value?", "Absolute value is distance from zero, always non-negative. |5| = 5 and |-5| = 5."),
    ("What is a set?", "A set is a collection of distinct objects. The set of vowels is {a, e, i, o, u}."),
    ("What is a union of sets?", "Union A U B contains everything in A or B. Example: {1,2} U {2,3} = {1,2,3}."),
    ("What is an intersection of sets?", "Intersection A n B contains only common elements. {1,2} n {2,3} = {2}."),
    ("What is a subset?", "A subset contains only elements of another set. {1,2} is a subset of {1,2,3}."),
    ("What is a matrix?", "A matrix is a rectangular array of numbers in rows and columns. A 2x2 matrix has 2 rows and 2 columns."),
    ("What is matrix multiplication?", "Multiply rows of the first matrix by columns of the second. For 2x2 matrices, Cij = ai1 x b1j + ai2 x b2j."),
    ("What is a determinant?", "For a 2x2 matrix [[a, b], [c, d]], determinant = ad - bc."),
    ("What is a vector?", "A vector has magnitude and direction, like (3, 4). Its magnitude is sqrt(3^2 + 4^2) = 5."),
    ("What is a dot product?", "Dot product of (a, b) and (c, d) is ac + bd. It measures how much two vectors point the same way."),
    ("What is a cross product?", "Cross product of two 3D vectors gives a vector perpendicular to both."),
    ("What is an eigenvalue?", "An eigenvalue lambda satisfies A v = lambda v for a non-zero vector v. It shows how the matrix scales that direction."),
    ("What is a derivative?", "A derivative is the rate of change of a function. The derivative of x^2 is 2x and of x^3 is 3x^2."),
    ("What is the power rule?", "For f(x) = x^n, derivative = n x^(n - 1). Example: derivative of x^5 is 5x^4."),
    ("What is a partial derivative?", "A partial derivative is the derivative with respect to one variable while the others stay fixed."),
    ("What is the chain rule?", "Derivative of f(g(x)) is f'(g(x)) x g'(x). Example: d/dx of (2x + 1)^2 = 2(2x + 1) x 2 = 4(2x + 1)."),
    ("What is the product rule?", "Derivative of u v is u'v + uv'."),
    ("What is the quotient rule?", "Derivative of u / v is (u'v - uv') / v^2."),
    ("What is an integral?", "An integral finds the area under a curve. The integral of x is x^2 / 2 + C."),
    ("What is the indefinite integral?", "The indefinite integral gives a family of functions plus C. Integral of x^2 dx = x^3 / 3 + C."),
    ("What is a definite integral?", "A definite integral gives a number: the area between limits. Integral of x from 0 to 2 is 2."),
    ("What is integration by parts?", "Integral of u dv = uv - integral of v du. It is the reverse of the product rule."),
    ("What is a limit?", "A limit is the value a function approaches as the input approaches a point. lim x->2 of x^2 is 4."),
    ("What is continuity?", "A function is continuous at a point if the limit equals the function value there, with no jump or hole."),
    ("What is a Taylor series?", "A Taylor series writes a function as an infinite sum of terms from its derivatives at a point. e^x = 1 + x + x^2/2! + x^3/3! + ..."),
    ("What is a differential equation?", "A differential equation has derivatives as unknowns. dy/dx = 2x has solution y = x^2 + C."),
    ("What is a logarithm?", "A logarithm answers what power gives a number. log10 of 1000 is 3 because 10^3 = 1000."),
    ("What is a natural logarithm?", "ln is logarithm with base e (about 2.718). ln(e) = 1 and ln(1) = 0."),
    ("What is a prime factorisation?", "Writing a number as a product of primes. 12 = 2 x 2 x 3."),
    ("What is modulo?", "Modulo gives the remainder. 17 mod 5 = 2 because 17 = 3 x 5 + 2."),
    ("What is a permutation?", "A permutation is an arrangement where order matters. nPr = n! / (n - r)!."),
    ("What is a combination?", "A combination is a selection where order does not matter. nCr = n! / (r! (n - r)!)."),
    ("What is the binomial theorem?", "(a + b)^n = sum of nCr a^(n-r) b^r for r from 0 to n."),
    ("What is an arithmetic progression?", "An arithmetic progression adds a fixed difference each step, like 2, 5, 8, 11. nth term = a + (n - 1)d."),
    ("What is a geometric progression?", "A geometric progression multiplies by a fixed ratio each step, like 3, 6, 12, 24. nth term = a r^(n-1)."),
    ("What is the sum of an arithmetic series?", "Sum = n/2 x (first + last). For 1 + 2 + ... + 100 it is 5050."),
    ("What is the sum of a geometric series?", "For ratio r not 1, sum = a(1 - r^n) / (1 - r)."),
    ("What is a complex number?", "A complex number is a + bi where i^2 = -1. 3 + 4i has real part 3 and imaginary part 4."),
    ("What is the modulus of a complex number?", "For a + bi, modulus = sqrt(a^2 + b^2). For 3 + 4i it is 5."),
    ("What is trigonometry?", "Trigonometry studies angles and sides. In a right triangle: sin = opposite/hypotenuse, cos = adjacent/hypotenuse, tan = opposite/adjacent."),
    ("What is sine of 90 degrees?", "sin 90 degrees = 1."),
    ("What is cosine of 0 degrees?", "cos 0 degrees = 1."),
    ("What is the sine rule?", "a / sin A = b / sin B = c / sin C for any triangle."),
    ("What is the cosine rule?", "c^2 = a^2 + b^2 - 2ab cos C for any triangle."),
    ("What is a radian?", "A radian is the angle made by an arc equal to the radius. 180 degrees = pi radians."),
    ("What is statistics?", "Statistics is collecting, summarising and interpreting data."),
    ("What is the mean?", "The mean is the sum of values divided by how many there are. Mean of 2, 4, 6 is 4."),
    ("What is the median?", "The median is the middle value when sorted. Median of 1, 3, 7 is 3."),
    ("What is the mode?", "The mode is the most frequent value. Mode of 2, 2, 5 is 2."),
    ("What is range in statistics?", "Range = largest value - smallest value."),
    ("What is standard deviation?", "Standard deviation measures how spread out data is from the mean. Small means close together."),
    ("What is variance?", "Variance is the average of squared differences from the mean. Standard deviation is its square root."),
    ("What is probability?", "Probability is the chance of an event: favourable outcomes / total outcomes. It is between 0 and 1."),
    ("What is Bayes theorem?", "P(A|B) = P(B|A) x P(A) / P(B). It updates a probability with new evidence."),
    ("What is a graph in maths?", "A graph is points (vertices) connected by lines (edges). Graph theory studies such structures."),
    ("What is a binary number?", "Binary uses only 0 and 1. 1010 in binary is 10 in decimal."),
    ("What is a hexadecimal number?", "Hexadecimal uses 0-9 and A-F. 0xFF is 255 in decimal."),
    ("What is a rational expression?", "A rational expression is a ratio of two polynomials, like (x + 1) / (x - 2)."),
    ("What is an inequality?", "An inequality compares expressions with <, >, <= or >=. 2x < 8 gives x < 4."),
    ("What is a system of equations?", "Two or more equations with the same variables. Solve them together to find the common values."),
    ("What is a polynomial?", "A polynomial is a sum of terms with non-negative integer powers, like 3x^3 - 2x + 7."),
    ("What is the degree of a polynomial?", "The degree is the highest power of the variable. 3x^3 - 2x + 7 has degree 3."),
    ("What is a surd?", "A surd is an irrational root, like sqrt(2) or sqrt(3)."),
    ("What is rationalising the denominator?", "Multiply top and bottom by the conjugate. 1/sqrt(2) becomes sqrt(2)/2."),
    ("What is a function domain?", "The domain is all allowed inputs of a function. For 1/x, x cannot be 0."),
    ("What is a function range?", "The range is all possible outputs. For f(x) = x^2 the range is y >= 0."),
    ("What is an inverse function?", "An inverse function undoes the original. If f(x) = 2x + 1, its inverse is (x - 1) / 2."),
    ("What is an asymptote?", "An asymptote is a line a curve approaches but never touches. y = 1/x has asymptotes x = 0 and y = 0."),
    ("What is a parabola?", "A parabola is the graph of a quadratic, y = ax^2 + bx + c. It is U shaped."),
    ("What is a vertex of a parabola?", "The turning point. For y = ax^2 + bx + c, x = -b / 2a."),
    ("What is a circle equation?", "(x - h)^2 + (y - k)^2 = r^2 is a circle with centre (h, k) and radius r."),
    ("What is a conic section?", "A curve made by cutting a cone: circle, ellipse, parabola or hyperbola."),
    ("What is an arithmetic mean?", "The average: add all values and divide by the count."),
    ("What is a geometric mean?", "Geometric mean of n numbers is the nth root of their product. For 4 and 9 it is 6."),
    ("What is the harmonic mean?", "Harmonic mean of n numbers is n divided by the sum of their reciprocals."),
    ("What is an approximation?", "A value close to the exact answer. 3.14 is an approximation of pi."),
    ("What is rounding?", "Rounding keeps a number close to a chosen place. 3.67 rounded to one decimal is 3.7."),
    ("What is scientific notation?", "Numbers are written as a x 10^n with 1 <= a < 10. 2500 = 2.5 x 10^3."),
    ("What is unit conversion?", "Changing units with ratios. 1 km = 1000 m, 1 hour = 60 minutes, 1 kg = 1000 g."),
    ("What is speed?", "Speed = distance / time. A car covering 120 km in 2 hours has speed 60 km/h."),
    ("What is acceleration?", "Acceleration is change in velocity over time. Unit: m/s^2."),
    ("What is force?", "Force = mass x acceleration. Unit: newton."),
    ("What is density?", "Density = mass / volume. Unit: kg/m^3 or g/cm^3."),
    ("What is significant figures?", "Significant figures are the meaningful digits in a measurement. 0.00420 has three."),
    ("What is a proof?", "A proof is a logical argument that a statement is true from definitions and known results."),
    ("What is mathematical induction?", "To prove for all n: show for n = 1, assume for n = k, then prove for n = k + 1."),
    ("What is contradiction in a proof?", "Assume the opposite, show it leads to a false statement, so the original must be true."),
    ("What is a counterexample?", "A single case that disproves a statement. 2 is a counterexample to all primes are odd."),
]
for q, a in concepts:
    add(q, a)

# ---- word problems ---------------------------------------------------------
words = [
    ("A pen costs 15 rupees. How much do 4 pens cost?", "15 x 4 = 60. Four pens cost 60 rupees."),
    ("I had 200 rupees and spent 65 on a book. How much is left?", "200 - 65 = 135. 135 rupees are left."),
    ("A class has 30 students and 6 are absent. How many are present?", "30 - 6 = 24. 24 students are present."),
    ("A train travels at 60 km/h for 3 hours. What distance does it cover?", "Distance = 60 x 3 = 180 km."),
    ("A book costs 80 rupees with a 25% discount. What is the final price?", "Discount = 80 x 25 / 100 = 20. Final price = 80 - 20 = 60 rupees."),
    ("A room is 4 m long and 3 m wide. What is its area?", "Area = 4 x 3 = 12 square metres."),
    ("A car goes 50 km/h for 4 hours. How far does it travel?", "Distance = 50 x 4 = 200 km."),
    ("What is 15% of 20?", "20 x 15 / 100 = 3."),
    ("If 2x = 10, what is x?", "x = 10 / 2 = 5."),
    ("If 3x + 2 = 11, what is x?", "3x = 11 - 2 = 9, so x = 3."),
    ("What is 50% of 80?", "80 / 2 = 40. 50% of 80 = 40."),
    ("What is 10% of 500?", "500 / 10 = 50. 10% of 500 = 50."),
    ("What is the average of 4, 8 and 12?", "Sum = 24, count = 3, average = 24 / 3 = 8."),
    ("What is the simple interest on 1000 rupees at 5% for 2 years?", "Interest = 1000 x 5 x 2 / 100 = 100 rupees."),
    ("What is 25% as a fraction?", "25% = 25/100 = 1/4."),
    ("What is 3/4 as a decimal?", "3/4 = 0.75."),
    ("What is the next number: 2, 4, 6, 8?", "Each term adds 2, so next is 10."),
    ("What is the next number: 3, 6, 12, 24?", "Each term doubles, so next is 48."),
    ("A coin is tossed once. What is the probability of heads?", "There are 2 outcomes and 1 is heads, so probability = 1/2 = 0.5."),
    ("What is the speed if a car covers 120 km in 2 hours?", "Speed = distance / time = 120 / 2 = 60 km/h."),
]
for q, a in words:
    add(q, a)

with open("math.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("math rows:", len(rows))
