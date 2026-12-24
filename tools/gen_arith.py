#!/usr/bin/env python3
"""Generate arith.jsonl: multiplication methods and focused arithmetic drills.

The broad math pool teaches many facts, but a small model still confuses close
facts such as 17 x 6 with 16 x 6. This pool is small and targeted, so every
lesson is rehearsed several times per training run. It teaches the method
(decompose by place value, repeated addition, check with division) instead of
only memorising answers.

Deterministic: run from the repo root with  python3 tools/gen_arith.py
"""
import json

rows = []
seen = set()


def add(user, answer):
    user, answer = user.strip(), answer.strip()
    if not user or user in seen:
        return
    seen.add(user)
    rows.append({"user": user, "assistant": answer})


def mul_steps(a, b):
    tens, ones = (a // 10) * 10, a % 10
    return (
        f"{a} x {b} = ({tens} + {ones}) x {b} = {tens * b} + {ones * b} = {a * b}."
    )


# ---------------------------------------------------------------- concepts
add("How do I multiply 17 x 6?", mul_steps(17, 6) + " So 17 x 6 = 102.")
add("What is 17 x 6?", "17 x 6 = 102.")
add("What is 17 times 6?", "17 times 6 is 102.")
add("Calculate 17 * 6.", "17 * 6 = 102.")
add("What is 6 x 17?", "6 x 17 = 102. Multiplication is commutative, so the order does not matter.")
add("What is 16 x 6?", "16 x 6 = 96. Add one more group of 6 to get 17 x 6 = 102.")
add("What is 17 x 5?", "17 x 5 = 85. Add 17 to get 17 x 6 = 102.")
add("Someone says 17 x 6 = 94. Is that correct?", "No. 17 x 6 = 102. Break it up: 10 x 6 = 60 and 7 x 6 = 42, then 60 + 42 = 102.")
add("Why is 17 x 6 not 94?", "94 is 8 less than 102. 17 x 6 = (10 + 7) x 6 = 60 + 42 = 102, so 94 is wrong.")
add("What is 5 + 5 + 5 + 5?", "5 + 5 + 5 + 5 = 20. There are four groups of 5, so 4 x 5 = 20.")
add("What is 5+5+5+5?", "5+5+5+5 = 20, because four fives make 20 (4 x 5 = 20).")
add("Someone says 5 + 5 + 5 + 5 = 25. Is that correct?", "No. Four fives make 20, not 25. 5 + 5 + 5 + 5 = 20, and 5 x 5 = 25 is five groups of five.")
add("Is 5 + 5 + 5 + 5 = 25?", "No, it is 20. 5 x 4 = 20. 5 x 5 = 25 needs five fives.")
add("What is repeated addition?", "Repeated addition means adding the same number several times. Four groups of 5 is 5 + 5 + 5 + 5 = 20, which is the same as 4 x 5 = 20.")
add("How do I turn repeated addition into multiplication?", "Count how many equal groups there are, then multiply the group size by the count. 7 + 7 + 7 is three groups of 7, so 3 x 7 = 21.")
add("How do I multiply a two-digit number by a one-digit number?", "Split the two-digit number into tens and ones, multiply each part, then add. Example: 17 x 6 = (10 x 6) + (7 x 6) = 60 + 42 = 102.")
add("How do I multiply 23 x 7?", mul_steps(23, 7) + " So 23 x 7 = 161.")
add("How do I multiply 34 x 6?", mul_steps(34, 6) + " So 34 x 6 = 204.")
add("How do I multiply 48 x 9?", mul_steps(48, 9) + " So 48 x 9 = 432.")
add("How do I multiply 56 x 4?", mul_steps(56, 4) + " So 56 x 4 = 224.")
add("How do I multiply 67 x 3?", mul_steps(67, 3) + " So 67 x 3 = 201.")
add("How do I multiply 78 x 8?", mul_steps(78, 8) + " So 78 x 8 = 624.")
add("How do I multiply 89 x 5?", mul_steps(89, 5) + " So 89 x 5 = 445.")
add("How do I multiply 91 x 7?", mul_steps(91, 7) + " So 91 x 7 = 637.")
add("How do I multiply 99 x 9?", mul_steps(99, 9) + " So 99 x 9 = 891.")
add("How do I multiply 38 x 6?", mul_steps(38, 6) + " So 38 x 6 = 228.")
add("What is 38 x 6?", "38 x 6 = 228.")
add("What is 38 x 6? Show the steps.", mul_steps(38, 6) + " So 38 x 6 = 228.")
add("What is 37 x 6?", "37 x 6 = 222. Add one more 6 to get 38 x 6 = 228.")
add("What is 39 x 6?", "39 x 6 = 234. Subtract one 6 to get 38 x 6 = 228.")
add("What is 38 x 5?", "38 x 5 = 190. Add 38 to get 38 x 6 = 228.")
add("What is 38 x 7?", "38 x 7 = 266. Subtract 38 to get 38 x 6 = 228.")
add("What is 40 x 6?", "40 x 6 = 240. Subtract 2 x 6 = 12 to get 38 x 6 = 228.")
add("How do I multiply 12 x 13?", "12 x 13 = (10 + 2) x (10 + 3) = 100 + 30 + 20 + 6 = 156.")
add("How do I multiply 17 x 23?", "17 x 23 = (10 + 7) x 23 = 230 + 161 = 391.")
add("How do I multiply 24 x 16?", "24 x 16 = 24 x (10 + 6) = 240 + 144 = 384.")
add("How do I multiply 35 x 12?", "35 x 12 = 35 x (10 + 2) = 350 + 70 = 420.")
add("How do I multiply 47 x 21?", "47 x 21 = 47 x (20 + 1) = 940 + 47 = 987.")
add("How do I multiply by 10?", "Multiplying a whole number by 10 appends a zero: 17 x 10 = 170, 230 x 10 = 2300.")
add("How do I multiply by 5?", "Multiply by 10 and halve it: 17 x 5 = 170 / 2 = 85.")
add("How do I multiply by 9?", "Multiply by 10 and subtract the number once: 17 x 9 = 170 - 17 = 153.")
add("How do I multiply by 11?", "For a two-digit number, add its digits and put the sum between them when it is below 10: 23 x 11 = 253. If the sum is 10 or more, carry: 47 x 11 = 517.")
add("How do I check a multiplication answer?", "Divide the answer by one factor: if 17 x 6 = 102, then 102 / 6 must be 17. You can also estimate (17 x 6 is about 20 x 6 = 120) or check the last digit (7 x 6 ends in 2).")
add("What is a fact family for 17 x 6?", "The fact family is 17 x 6 = 102, 6 x 17 = 102, 102 / 6 = 17 and 102 / 17 = 6.")
add("What is the commutative property of multiplication?", "It means a x b = b x a. For example, 17 x 6 = 6 x 17 = 102.")
add("What is the distributive property?", "Multiplication distributes over addition: a x (b + c) = (a x b) + (a x c). Example: 17 x 6 = (10 + 7) x 6 = 60 + 42 = 102.")
add("How do I multiply three numbers?", "Multiply them in any order. 2 x 3 x 4 = 6 x 4 = 24.")
add("How do I multiply decimals?", "Ignore the decimal point, multiply the whole numbers, then put the decimal point back. 1.7 x 6: 17 x 6 = 102, and 1.7 has one decimal place, so 1.7 x 6 = 10.2.")
add("How do I multiply negative numbers?", "Multiply the absolute values, then apply the sign rule: negative x positive = negative, negative x negative = positive. So -17 x 6 = -102 and -17 x -6 = 102.")
add("What is 17 x 0?", "17 x 0 = 0. Any number times zero is zero.")
add("What is 17 x 1?", "17 x 1 = 17. Any number times one stays the same.")
add("What is 17 squared?", "17 squared means 17 x 17 = 289.")
add("What is the 17 times table?", "17, 34, 51, 68, 85, 102, 119, 136, 153, 170, 187, 204.")
add("What is the 19 times table?", "19, 38, 57, 76, 95, 114, 133, 152, 171, 190, 209, 228.")
add("What is the 13 times table?", "13, 26, 39, 52, 65, 78, 91, 104, 117, 130, 143, 156.")
add("A box holds 17 pencils. How many pencils are in 6 boxes?", "6 boxes x 17 pencils = 102 pencils.")
add("A bag has 5 apples. How many apples are in 4 bags?", "4 bags x 5 apples = 20 apples.")
add("A bag has 5 apples. How many apples are in 5 bags?", "5 bags x 5 apples = 25 apples.")
add("What is 5 x 5?", "5 x 5 = 25, because five groups of five make 25.")
add("What is 5 x 4?", "5 x 4 = 20, because four groups of five make 20.")

# ------------------------------------------- focused 13-19 x 2-9 tables
for a in range(13, 20):
    for b in range(2, 10):
        add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}.")
        add(f"{a} times {b}", f"{a} times {b} is {a * b}.")
        add(f"What is {a} x {b}? Show the steps.", mul_steps(a, b))

# ------------------------------------------------- 2-digit x 1-digit drills
for a, b in [(11, 7), (12, 8), (14, 6), (15, 7), (16, 8), (18, 4), (19, 6),
             (37, 6), (38, 5), (38, 6), (38, 7), (39, 6),
             (21, 9), (22, 7), (25, 8), (27, 6), (28, 9), (32, 7), (36, 8),
             (41, 6), (43, 7), (52, 9), (63, 4), (74, 8), (85, 6), (96, 7)]:
    add(f"What is {a} x {b}?", f"{a} x {b} = {a * b}.")
    add(f"What is {a} x {b}? Show the steps.", mul_steps(a, b))

# ------------------------------------------------- repeated addition drills
for d in range(2, 10):
    for n in range(2, 7):
        expr = " + ".join([str(d)] * n)
        add(f"What is {expr}?", f"{expr} = {n * d}, because there are {n} groups of {d} and {n} x {d} = {n * d}.")
        add(f"What is {d} added {n} times?", f"{d} added {n} times is {n} x {d} = {n * d}.")
        add(f"Rewrite {expr} as multiplication.", f"{expr} = {n} x {d} = {n * d}.")

# ------------------------------------------------------- squares and doubles
for n in range(13, 21):
    add(f"What is {n} squared?", f"{n} squared is {n} x {n} = {n * n}.")
for n in range(11, 26):
    add(f"What is double {n}?", f"Double {n} is {n} + {n} = {n * 2}, which is also {n} x 2 = {n * 2}.")

# ------------------------------------------------------------- percentages
for pct, num in [(10, 200), (15, 200), (20, 200), (25, 200), (50, 200),
                 (5, 200), (15, 100), (15, 300), (10, 150), (30, 200),
                 (12, 200), (75, 200)]:
    value = pct * num // 100
    add(f"What is {pct}% of {num}?",
        f"{pct}% means {pct}/100 = {pct / 100:g}. Multiply {pct / 100:g} x {num} = {value}. "
        f"So {pct}% of {num} is {value}.")
    add(f"What is {pct} percent of {num}?",
        f"{pct} percent of {num} is {value}, because ({pct}/100) x {num} = {value}.")
    add(f"How do I find {pct}% of {num}?",
        f"Percent means per hundred. {pct}% = {pct}/100. Multiply by {num}: "
        f"({pct}/100) x {num} = {value}.")
add("What is 15% of 200? Check the decimal place.",
    "15% = 15/100 = 0.15. Then 0.15 x 200 = 30. So 15% of 200 is 30, not 0.3. "
    "0.3 would be 0.15% of 200, which is much smaller.")
add("Why is 15% of 200 equal to 30 and not 0.3?",
    "Because 15% is 15/100 = 0.15, and 0.15 x 200 = 30. Multiplying by 200 moves the "
    "decimal two places, so the answer is 30, not 0.3.")
add("What is 0.15 x 200?",
    "0.15 x 200 = 30. Multiplying by 200 moves the decimal point two places to the right.")

# --------------------------------------------- addition and subtraction checks
for a, b in [(12, 9), (12, 8), (13, 9), (12, 10), (9, 12), (9, 6), (7, 8),
             (5, 7), (6, 7), (8, 9), (12, 7), (11, 9)]:
    add(f"What is {a} + {b}?", f"{a} + {b} = {a + b}.")
    add(f"What is {a} + {b}? Show the steps.",
        f"{a} + {b} = {a + b}. Check by subtracting: {a + b} - {b} = {a}, so {a + b} is correct.")
    add(f"What is {a + b} - {b}?", f"{a + b} - {b} = {a}. Check: {a} + {b} = {a + b}.")
    add(f"What is {a + b} - {a}?", f"{a + b} - {a} = {b}. Check: {a} + {b} = {a + b}.")
add("What is 12 + 9? Check by subtracting 9.",
    "12 + 9 = 21. Check: 21 - 9 = 12, so the answer 21 is correct, not 20 or 22.")
add("What is 12 + 9? Check by subtracting 12.",
    "12 + 9 = 21. Check: 21 - 12 = 9, so 12 + 9 is 21.")

with open("arith.jsonl", "w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"wrote {len(rows)} arithmetic lessons to arith.jsonl")
