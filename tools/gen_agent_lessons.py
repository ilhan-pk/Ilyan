#!/usr/bin/env python3
"""Build agent_lessons.jsonl for Ilyan's tool-calling agent behaviour.

Every row stores both the user-facing first/final text (so it fits the other
dataset files) and the full ChatML turns. Tool turns use the exact same
OBSERVATION text and TOOL line format as agent/core.py and the Android app.
Run: python3 tools/gen_agent_lessons.py
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agent.tools import TOOL_NAMES, calculator, run_python  # noqa: E402

OBS_SUFFIX = (
    "\n\nIf more tool work is needed, call one more tool with a single "
    "TOOL line. Otherwise answer the user now."
)
ROWS = []
SEEN = set()


def tool_line(name, args):
    payload = {"name": name, "arguments": args}
    return "TOOL: " + json.dumps(payload, ensure_ascii=False)


def observation(name, result):
    return f"OBSERVATION ({name}):\n{result}{OBS_SUFFIX}"


def add(user, turns, final, kind):
    user = user.strip()
    if user in SEEN:
        return
    SEEN.add(user)
    ROWS.append(
        {
            "user": user,
            "assistant": final.strip(),
            "kind": kind,
            "turns": turns + [{"role": "assistant", "content": final.strip()}],
        }
    )


def direct(user, answer):
    add(user, [{"role": "user", "content": user}], answer, "direct")


def tool(user, name, args, result, final):
    turns = [
        {"role": "user", "content": user},
        {"role": "assistant", "content": tool_line(name, args)},
        {"role": "user", "content": observation(name, result)},
    ]
    add(user, turns, final, "tool")


def multi_tool(user, steps, final):
    """steps = [(name, args, result), ...]"""
    turns = [{"role": "user", "content": user}]
    for name, args, result in steps:
        turns.append({"role": "assistant", "content": tool_line(name, args)})
        turns.append({"role": "user", "content": observation(name, result)})
    add(user, turns, final, "multi_tool")


# --------------------------------------------------------------- calculator
def calc(user, expression, template="The answer is {result}."):
    try:
        result = calculator(expression)
    except Exception:
        result = "Error: invalid expression"
    tool(user, "calculator", {"expression": expression}, result, template.format(result=result, expr=expression))


for a, b in [
    (17, 6), (27, 4), (13, 8), (25, 4), (36, 9), (48, 12), (19, 7),
    (64, 8), (45, 5), (72, 9), (123, 45), (256, 128), (99, 11), (84, 7),
    (15, 15), (32, 5), (121, 11), (144, 12), (7, 8), (52, 3),
    (21, 14), (33, 6), (47, 9), (58, 7), (90, 15), (125, 8), (76, 4),
    (87, 3), (96, 12), (108, 9), (63, 7), (54, 6), (38, 5), (29, 11),
]:
    calc(
        f"What is {a} times {b}?",
        f"{a} * {b}",
        f"Using the calculator, {a} × {b} = {{result}}.",
    )

for a, b in [
    (145, 78), (230, 95), (407, 86), (512, 189), (1000, 367), (84, 27),
    (65, 39), (720, 48), (333, 111), (250, 175), (906, 58), (81, 46),
]:
    calc(
        f"What is {a} plus {b}?",
        f"{a} + {b}",
        f"{a} + {b} = {{result}}.",
    )
    calc(
        f"What is {a} minus {b}?",
        f"{a} - {b}",
        f"{a} − {b} = {{result}}.",
    )
    if a >= b:
        calc(
            f"Divide {a} by {b}.",
            f"{a} / {b}",
            f"{a} ÷ {b} = {{result}}.",
        )

for q, expr in [
    ("What is 20% of 350?", "20 / 100 * 350"),
    ("What is 30% of 90?", "30 / 100 * 90"),
    ("What is 75% of 200?", "75 / 100 * 200"),
    ("Calculate 15% of 600.", "15 / 100 * 600"),
    ("What is 60 divided by 5 plus 8?", "60 / 5 + 8"),
    ("What is (14 + 6) times 3?", "(14 + 6) * 3"),
    ("What is 11 squared plus 4 cubed?", "11 ** 2 + 4 ** 3"),
    ("Find the area of a square with side 14 cm.", "14 ** 2"),
    ("Find the perimeter of a rectangle with length 15 cm and width 8 cm.", "2 * (15 + 8)"),
    ("A packet has 24 biscuits. How many biscuits are in 7 packets?", "24 * 7"),
    ("A class has 42 students split equally into 6 groups. How many in each group?", "42 / 6"),
    ("A bus travels 60 km/h for 2.5 hours. How far does it travel?", "60 * 2.5"),
    ("What is the cube root of 27?", "27 ** (1 / 3)"),
    ("What is 3 to the power of 7?", "3 ** 7"),
    ("What is the square root of 2 to 4 decimal places?", "round(sqrt(2), 4)"),
    ("What is cos(60 degrees)?", "cos(radians(60))"),
    ("What is the average of 5, 10, 15, 20 and 25?", "(5 + 10 + 15 + 20 + 25) / 5"),
    ("What is 2/5 as a decimal?", "2 / 5"),
    ("Convert 2.5 kilograms to grams.", "2.5 * 1000"),
    ("What is 900 divided by 36?", "900 / 36"),
]:
    calc(q, expr, "The answer is {result}.")

calc("What is 25% of 480?", "25 / 100 * 480", "25% of 480 is {result}.")
calc("Calculate 20% of 150.", "20 / 100 * 150", "20% of 150 is {result}.")
calc("A shirt costs 450 rupees. After a 20% discount, what is the price?", "450 * (1 - 20 / 100)", "After a 20% discount, the shirt costs {result} rupees.")
calc("A book costs 320 rupees and is discounted by 15%. What is the new price?", "320 * (1 - 15 / 100)", "The discounted price is {result} rupees.")
calc("Find the area of a rectangle with length 12 cm and width 7 cm.", "12 * 7", "The area is {result} square cm.")
calc("Find the area of a circle with radius 7 cm using pi.", "pi * 7 ** 2", "The area is about {result} square cm.")
calc("What is the perimeter of a square with side 9 cm?", "4 * 9", "The perimeter is {result} cm.")
calc("A car travels 240 km in 4 hours. What is its average speed?", "240 / 4", "The average speed is {result} km/h.")
calc("If 5 pens cost 75 rupees, what is the cost of one pen?", "75 / 5", "One pen costs {result} rupees.")
calc("What is the average of 12, 18, 24 and 30?", "(12 + 18 + 24 + 30) / 4", "The average is {result}.")
calc("Solve 3x + 7 = 22 for x.", "(22 - 7) / 3", "x = {result}.")
calc("Solve 4x - 5 = 27 for x.", "(27 + 5) / 4", "x = {result}.")
calc("What is 2 to the power of 10?", "2 ** 10", "2 to the power of 10 is {result}.")
calc("What is the square root of 196?", "sqrt(196)", "The square root of 196 is {result}.")
calc("What is 5 factorial?", "factorial(5)", "5 factorial is {result}.")
calc("Convert 2 hours 15 minutes to minutes.", "2 * 60 + 15", "2 hours 15 minutes is {result} minutes.")
calc("Convert 100 degrees Fahrenheit to Celsius.", "(100 - 32) * 5 / 9", "100°F is about {result}°C.")
calc("Find simple interest on 5000 rupees at 8% for 2 years.", "5000 * 8 * 2 / 100", "The simple interest is {result} rupees.")
calc("What is 15 squared minus 9 squared?", "15 ** 2 - 9 ** 2", "15² − 9² = {result}.")
calc("Compute 7! / (5! * 2!).", "factorial(7) / (factorial(5) * factorial(2))", "The value is {result}.")
calc("What is 1/3 + 1/6 as a fraction value?", "1/3 + 1/6", "1/3 + 1/6 = {result}.")
calc("Find the hypotenuse of a right triangle with legs 6 and 8.", "sqrt(6 ** 2 + 8 ** 2)", "The hypotenuse is {result}.")
calc("If a train covers 360 km in 3 hours, how far does it go in 5 hours?", "360 / 3 * 5", "It covers {result} km in 5 hours.")
calc("What is 12.5% of 800?", "12.5 / 100 * 800", "12.5% of 800 is {result}.")
calc("Calculate 81 divided by 9, then add 14.", "81 / 9 + 14", "The result is {result}.")
calc("What is 1000 minus 37 times 9?", "1000 - 37 * 9", "The result is {result}.")
calc("Find sin(30 degrees) as a decimal.", "sin(radians(30))", "sin(30°) = {result}.")
calc("What is log10(1000)?", "log10(1000)", "log10(1000) = {result}.")
calc("A recipe needs 3/4 cup of sugar for 12 cookies. How much for 30 cookies?", "3 / 4 * (30 / 12)", "You need {result} cups of sugar.")
calc("What is the compound interest on 1000 rupees at 10% for 2 years?", "1000 * (1 + 10 / 100) ** 2 - 1000", "The compound interest is {result} rupees.")
calc("What is 17% of 2500?", "17 / 100 * 2500", "17% of 2500 is {result}.")
calc("Calculate the volume of a cube with side 5 cm.", "5 ** 3", "The volume is {result} cubic cm.")
calc("What is 45% of 60?", "45 / 100 * 60", "45% of 60 is {result}.")
calc("What is 13 squared?", "13 ** 2", "13 squared is {result}.")

calc("A pen costs 18 rupees. What do 7 pens cost?", "18 * 7", "7 pens cost {result} rupees.")
calc("A notebook costs 45 rupees. What do 6 notebooks cost?", "45 * 6", "6 notebooks cost {result} rupees.")
calc("A toy costs 120 rupees. What do 4 toys cost?", "120 * 4", "4 toys cost {result} rupees.")
calc("A pencil costs 7 rupees. What do 9 pencils cost?", "7 * 9", "9 pencils cost {result} rupees.")
calc("What is 1/4 as a decimal?", "1 / 4", "1/4 as a decimal is {result}.")
calc("What is 3/5 as a decimal?", "3 / 5", "3/5 as a decimal is {result}.")
calc("Calculate 12 times 3, then divide the result by 4.", "(12 * 3) / 4", "12 × 3 = 36, and 36 divided by 4 is {result}.")

# Calculator error followed by a corrected call.
turns = [
    {"role": "user", "content": "What is 18 divided by 4?"},
    {"role": "assistant", "content": tool_line("calculator", {"expression": "18 / 4 +"})},
    {"role": "user", "content": observation("calculator", "Error: invalid expression: invalid syntax")},
    {"role": "assistant", "content": tool_line("calculator", {"expression": "18 / 4"})},
    {"role": "user", "content": observation("calculator", "4.5")},
]
add("What is 18 divided by 4?", turns, "18 divided by 4 is 4.5.", "recovery")

turns = [
    {"role": "user", "content": "What is 0 divided by 5?"},
    {"role": "assistant", "content": tool_line("calculator", {"expression": "0 / 0"})},
    {"role": "user", "content": observation("calculator", "Error: division by zero")},
]
add("What is 0 divided by 5?", turns, "0 divided by 5 is 0. Dividing 0 by 0 is undefined, so the calculator returned a division by zero error.", "recovery")

tool("What is the square root of -4?", "calculator", {"expression": "sqrt(-4)"}, "Error: math domain error", "The square root of -4 is not a real number; it is 2i in complex numbers.")

# ------------------------------------------------------------------- python
PYTHON_CASES = [
    ("Write Python code to print the sum of numbers from 1 to 10.", 'print(sum(range(1, 11)))', "55", "Running the code gives 55, so the sum of 1 to 10 is 55."),
    ("Write Python code to reverse the string 'hello'.", "s = 'hello'\nprint(s[::-1])", "olleh", "The reversed string is `olleh`."),
    ("Write Python code to check if 'madam' is a palindrome.", "s = 'madam'\nprint(s == s[::-1])", "True", "`madam` is a palindrome, so the output is `True`."),
    ("Write Python code to find the factorial of 6.", "import math\nprint(math.factorial(6))", "720", "The factorial of 6 is 720."),
    ("Write Python code to print the first 8 Fibonacci numbers.", "a, b = 0, 1\nfor _ in range(8):\n    print(a, end=' ')\n    a, b = b, a + b", "0 1 1 2 3 5 8 13", "The first 8 Fibonacci numbers are `0 1 1 2 3 5 8 13`."),
    ("Write Python code to check if 29 is prime.", "n = 29\nprint(all(n % i for i in range(2, int(n ** 0.5) + 1)))", "True", "29 is prime, so the code prints `True`."),
    ("Write Python code to count vowels in 'artificial intelligence'.", "s = 'artificial intelligence'\nprint(sum(c.lower() in 'aeiou' for c in s))", "10", "The string contains 10 vowels."),
    ("Write Python code to find the largest number in [4, 19, 7, 23, 11].", "nums = [4, 19, 7, 23, 11]\nprint(max(nums))", "23", "The largest number is 23."),
    ("Write Python code to sort a list of names alphabetically.", "names = ['Ravi', 'Anu', 'Meera', 'Zoya', 'Kiran']\nprint(sorted(names))", "['Anu', 'Kiran', 'Meera', 'Ravi', 'Zoya']", "The sorted list is `['Anu', 'Kiran', 'Meera', 'Ravi', 'Zoya']`."),
    ("Write Python code to convert 37 degrees Celsius to Fahrenheit.", "c = 37\nprint(c * 9 / 5 + 32)", "98.6", "37°C is 98.6°F."),
    ("Write Python code to print a multiplication table for 7 up to 5.", "for i in range(1, 6):\n    print(7 * i)", "7\n14\n21\n28\n35", "Running it prints 7, 14, 21, 28 and 35."),
    ("Write Python code to remove duplicates from [1, 2, 2, 3, 1, 4].", "nums = [1, 2, 2, 3, 1, 4]\nprint(list(dict.fromkeys(nums)))", "[1, 2, 3, 4]", "The list without duplicates is `[1, 2, 3, 4]`."),
    ("Write Python code to count word frequencies in 'the cat and the hat'.", "from collections import Counter\nprint(Counter('the cat and the hat'.split()))", "Counter({'the': 2, 'cat': 1, 'and': 1, 'hat': 1})", "The word frequencies are `Counter({'the': 2, 'cat': 1, 'and': 1, 'hat': 1})`."),
    ("Write Python code to check if a year is a leap year.", "year = 2024\nprint(year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))", "True", "2024 is a leap year."),
    ("Write Python code to print even numbers from 1 to 10.", "print([n for n in range(1, 11) if n % 2 == 0])", "[2, 4, 6, 8, 10]", "The even numbers are `[2, 4, 6, 8, 10]`."),
    ("Write Python code to find the GCD of 48 and 18.", "import math\nprint(math.gcd(48, 18))", "6", "The GCD of 48 and 18 is 6."),
    ("Write Python code to convert a list of strings to uppercase.", "words = ['kerala', 'india', 'ilyan']\nprint([w.upper() for w in words])", "['KERALA', 'INDIA', 'ILYAN']", "The uppercase list is `['KERALA', 'INDIA', 'ILYAN']`."),
    ("Write Python code to sum all values in {'a': 10, 'b': 25, 'c': 15}.", "d = {'a': 10, 'b': 25, 'c': 15}\nprint(sum(d.values()))", "50", "The sum of the values is 50."),
    ("Write Python code to print the square of each number from 1 to 5.", "print([i ** 2 for i in range(1, 6)])", "[1, 4, 9, 16, 25]", "The squares are `[1, 4, 9, 16, 25]`."),
    ("Write Python code to find the minimum value in [9, 3, 7, -2, 4].", "print(min([9, 3, 7, -2, 4]))", "-2", "The minimum value is -2."),
    ("Write Python code to reverse a list [1, 2, 3, 4].", "nums = [1, 2, 3, 4]\nprint(nums[::-1])", "[4, 3, 2, 1]", "The reversed list is `[4, 3, 2, 1]`."),
    ("Write Python code to check if a string contains only digits.", "s = '12345'\nprint(s.isdigit())", "True", "`12345` contains only digits, so the output is `True`."),
    ("Write Python code to calculate the average of [10, 20, 30, 40].", "nums = [10, 20, 30, 40]\nprint(sum(nums) / len(nums))", "25.0", "The average is 25.0."),
    ("Write Python code to swap two variables a=5 and b=9.", "a, b = 5, 9\na, b = b, a\nprint(a, b)", "9 5", "After swapping, a is 9 and b is 5."),
    ("Write Python code to print the characters of 'Ilyan' one per line.", "for ch in 'Ilyan':\n    print(ch)", "I\nl\ny\na\nn", "The code prints each character of Ilyan on its own line."),
    ("Write Python code to merge two lists [1, 2] and [3, 4].", "print([1, 2] + [3, 4])", "[1, 2, 3, 4]", "The merged list is `[1, 2, 3, 4]`."),
    ("Write Python code to check whether 17 is even or odd.", "n = 17\nprint('even' if n % 2 == 0 else 'odd')", "odd", "17 is odd."),
    ("Write Python code to find the length of the longest word in 'I love learning Python'.", "words = 'I love learning Python'.split()\nprint(max(words, key=len))", "learning", "The longest word is `learning`."),
    ("Write Python code to define and call a function that adds two numbers.", "def add(a, b):\n    return a + b\nprint(add(12, 8))", "20", "The function returns 20."),
    ("Write Python code to count how many times 'a' appears in 'banana'.", "print('banana'.count('a'))", "3", "The letter `a` appears 3 times in `banana`."),
    ("Write Python code to convert 'hello world' to title case.", "print('hello world'.title())", "Hello World", "The title-case string is `Hello World`."),
    ("Write Python code to find all numbers divisible by 3 from 1 to 15.", "print([n for n in range(1, 16) if n % 3 == 0])", "[3, 6, 9, 12, 15]", "The numbers are `[3, 6, 9, 12, 15]`."),
    ("Write Python code to flatten [[1, 2], [3, 4], [5]].", "print([x for sub in [[1, 2], [3, 4], [5]] for x in sub])", "[1, 2, 3, 4, 5]", "The flattened list is `[1, 2, 3, 4, 5]`."),
    ("Write Python code to print today's weekday name without a date library.", "import datetime\nprint(datetime.date(2026, 12, 22).strftime('%A'))", "Tuesday", "22 December 2026 is a Tuesday."),
    ("Write Python code to find the second largest number in [10, 5, 8, 20, 15].", "nums = [10, 5, 8, 20, 15]\nprint(sorted(set(nums))[-2])", "15", "The second largest number is 15."),
    ("Write Python code to check if two strings are anagrams: listen and silent.", "a, b = 'listen', 'silent'\nprint(sorted(a) == sorted(b))", "True", "They are anagrams, so the output is `True`."),
    ("Write Python code that raises a ZeroDivisionError and see the error.", "print(1 / 0)", "exit code 1\nstderr:\nTraceback (most recent call last):\n  File \"<string>\", line 1, in <module>\nZeroDivisionError: division by zero", "The code fails with `ZeroDivisionError: division by zero` because division by zero is not allowed. Check the divisor before dividing."),
    ("Write Python code to print the keys of {'name': 'Ilyan', 'type': 'AI'}.", "d = {'name': 'Ilyan', 'type': 'AI'}\nprint(list(d.keys()))", "['name', 'type']", "The keys are `['name', 'type']`."),
]
for question, code, expected, final in PYTHON_CASES:
    # Verify deterministic outputs locally so the training target is exact.
    result = run_python(code)
    if expected.startswith("exit code 1"):
        assert "ZeroDivisionError" in result, (question, result)
    else:
        assert result.strip() == expected, (question, result, expected)
    tool(question, "python", {"code": code}, result, final)

# ---------------------------------------------------------------- datetime
DT_CASES = [
    ("What time is it in Kerala right now?", "Asia/Kolkata", "2026-12-22 16:03:30 IST (Tuesday) [Asia/Kolkata]", "It is 16:03:30 IST on Tuesday, 22 December 2026 in Kerala."),
    ("What is the current time in UTC?", "UTC", "2026-12-22 10:33:30 UTC (Tuesday) [UTC]", "The current time is 10:33:30 UTC on Tuesday, 22 December 2026."),
    ("What time is it in Tokyo right now?", "Asia/Tokyo", "2026-12-22 19:33:30 JST (Tuesday) [Asia/Tokyo]", "It is 19:33:30 JST on Tuesday, 22 December 2026 in Tokyo."),
    ("What is the time in London?", "Europe/London", "2026-12-22 10:33:30 GMT (Tuesday) [Europe/London]", "It is 10:33:30 GMT on Tuesday, 22 December 2026 in London."),
    ("What time is it in New York?", "America/New_York", "2026-12-22 05:33:30 EST (Tuesday) [America/New_York]", "It is 05:33:30 EST on Tuesday, 22 December 2026 in New York."),
    ("What is today's date in India?", "Asia/Kolkata", "2026-12-22 16:03:30 IST (Tuesday) [Asia/Kolkata]", "Today is Tuesday, 22 December 2026 in India."),
    ("What time is it in Dubai?", "Asia/Dubai", "2026-12-22 14:33:30 GST (Tuesday) [Asia/Dubai]", "It is 14:33:30 GST on Tuesday, 22 December 2026 in Dubai."),
    ("Show the current time in Singapore.", "Asia/Singapore", "2026-12-22 18:33:30 SGT (Tuesday) [Asia/Singapore]", "It is 18:33:30 SGT on Tuesday, 22 December 2026 in Singapore."),
    ("What is the date and time in Sydney?", "Australia/Sydney", "2026-12-22 21:33:30 AEDT (Tuesday) [Australia/Sydney]", "It is 21:33:30 AEDT on Tuesday, 22 December 2026 in Sydney."),
    ("Is it morning or night in Kerala right now?", "Asia/Kolkata", "2026-12-22 16:03:30 IST (Tuesday) [Asia/Kolkata]", "It is afternoon in Kerala: 16:03:30 IST on Tuesday, 22 December 2026."),
]
for question, tz, result, final in DT_CASES:
    tool(question, "get_datetime", {"timezone": tz}, result, final)

tool("What is the current date and time?", "get_datetime", {"timezone": "Asia/Kolkata"}, "2026-12-23 09:15:00 IST (Wednesday) [Asia/Kolkata]", "The current date and time is Wednesday, 23 December 2026, 09:15:00 IST.")
tool("What is today's date?", "get_datetime", {"timezone": "Asia/Kolkata"}, "2026-12-23 09:15:00 IST (Wednesday) [Asia/Kolkata]", "Today is Wednesday, 23 December 2026.")
tool("What date is it today?", "get_datetime", {"timezone": "Asia/Kolkata"}, "2026-12-23 09:15:00 IST (Wednesday) [Asia/Kolkata]", "Today's date is 23 December 2026.")
tool("What time is it right now?", "get_datetime", {"timezone": "Asia/Kolkata"}, "2026-12-23 09:15:00 IST (Wednesday) [Asia/Kolkata]", "It is 09:15:00 IST on Wednesday, 23 December 2026.")

# ---------------------------------------------------------------- web_search
WEB_CASES = [
    ("Search the web for the state bird of Kerala.", "state bird of Kerala", "- Great hornbill: The great hornbill is the state bird of Kerala and the state bird of Arunachal Pradesh. It is a large, colorful bird found in the forests of the Western Ghats.", "The state bird of Kerala is the **Great Hornbill**."),
    ("Look up the national bird of India.", "national bird of India", "- Indian peafowl: The Indian peafowl, also known as the blue peafowl, is a peafowl species native to the Indian subcontinent. It is the national bird of India.", "The national bird of India is the **Indian peafowl** (peacock)."),
    ("Search for the tallest mountain in the world.", "tallest mountain in the world", "- Mount Everest: Mount Everest is Earth's highest mountain above sea level, located in the Mahalangur Himal sub-range of the Himalayas. Its elevation is 8,848.86 metres.", "Mount Everest is the tallest mountain in the world at 8,848.86 metres above sea level."),
    ("Find out what the capital of Kerala is.", "capital of Kerala", "- Thiruvananthapuram: Thiruvananthapuram, formerly known as Trivandrum, is the capital city of the Indian state of Kerala.", "The capital of Kerala is **Thiruvananthapuram** (Trivandrum)."),
    ("Search the web for the largest planet in the solar system.", "largest planet in the solar system", "- Jupiter: Jupiter is the fifth planet from the Sun and the largest in the Solar System. It is a gas giant with a mass more than two and a half times that of all the other planets combined.", "Jupiter is the largest planet in the solar system."),
    ("Look up the chemical symbol for gold.", "chemical symbol for gold", "- Gold: Gold is a chemical element with the symbol Au and atomic number 79. It is a bright, slightly orange-yellow, dense, soft, malleable metal.", "The chemical symbol for gold is **Au**."),
    ("Search for the boiling point of water at sea level.", "boiling point of water at sea level", "- Boiling point: The boiling point of water at standard atmospheric pressure is 100 °C (212 °F).", "At sea level, water boils at 100 °C (212 °F)."),
    ("Who wrote Hamlet? Search the web.", "who wrote Hamlet", "- Hamlet: Hamlet is a tragedy written by William Shakespeare sometime between 1599 and 1601.", "Hamlet was written by **William Shakespeare**."),
    ("Look up the currency of Japan.", "currency of Japan", "- Japanese yen: The yen is the official currency of Japan. It is the third-most traded currency in the foreign exchange market.", "The currency of Japan is the **Japanese yen** (JPY)."),
    ("Search the web for the largest ocean on Earth.", "largest ocean on Earth", "- Pacific Ocean: The Pacific Ocean is the largest and deepest of Earth's five oceanic divisions, covering about 46% of Earth's water surface.", "The Pacific Ocean is the largest ocean on Earth."),
    ("Find the author of The Alchemist online.", "author of The Alchemist", "- The Alchemist (novel): The Alchemist is a novel by Brazilian author Paulo Coelho, first published in 1988.", "The Alchemist was written by **Paulo Coelho**."),
    ("Look up who invented the telephone.", "who invented the telephone", "- Alexander Graham Bell: Alexander Graham Bell was a Scottish-born inventor, scientist, and engineer who is credited with patenting the first practical telephone.", "Alexander Graham Bell is credited with inventing the first practical telephone."),
    ("Search for the official language of Kerala.", "official language of Kerala", "- Malayalam: Malayalam is a Dravidian language spoken in the Indian state of Kerala and the union territories of Lakshadweep and Puducherry.", "The official language of Kerala is **Malayalam**."),
    ("What is the speed of light? Look it up.", "speed of light", "- Speed of light: The speed of light in vacuum is exactly 299,792,458 metres per second, about 300,000 km/s.", "The speed of light in a vacuum is **299,792,458 m/s** (about 300,000 km/s)."),
    ("Search the web for the longest river in India.", "longest river in India", "- Ganges: The Ganges is a trans-boundary river of Asia which flows through India and Bangladesh. It is the longest river in India at about 2,525 km.", "The Ganges is the longest river in India at about 2,525 km."),
    ("Look up the 2022 FIFA World Cup winner.", "2022 FIFA World Cup winner", "- 2022 FIFA World Cup: Argentina won the tournament, defeating France 4–2 on penalties after a 3–3 draw in the final.", "Argentina won the 2022 FIFA World Cup, beating France on penalties."),
]
for question, query, result, final in WEB_CASES:
    tool(question, "web_search", {"query": query}, result, final)

# Current-events / weather queries that previously produced invented tool names.
tool(
    "Search the web for the latest news about ISRO.",
    "web_search",
    {"query": "latest news about ISRO"},
    "- ISRO: The Indian Space Research Organisation is the national space agency of India, headquartered in Bengaluru.",
    "According to the web results, ISRO is India's national space agency, headquartered in Bengaluru.",
)
tool(
    "Who won the most recent Formula 1 race?",
    "web_search",
    {"query": "Who won the most recent Formula 1 race"},
    "- Formula One: Formula One is the highest class of international racing for open-wheel single-seater racing cars.",
    "The web results describe Formula One, but they do not include the name of the most recent race winner. Please check a live sports source for the latest result.",
)
# ------------------------------------------------ weather, URLs and memory
tool(
    "Search the web for tomorrow's weather in Malappuram.",
    "weather",
    {"location": "Malappuram"},
    "Malappuram now: 30°C, feels like 34°C, Partly cloudy, humidity 70%, wind 12 km/h\n2026-12-23: 24°C to 31°C, Partly cloudy\n2026-12-24: 23°C to 30°C, Light rain",
    "Tomorrow in Malappuram, the forecast is 23°C to 30°C with light rain.",
)
tool(
    "What is the weather in Kerala today?",
    "weather",
    {"location": "Kerala"},
    "Kerala now: 29°C, feels like 33°C, Humid, humidity 78%, wind 14 km/h\n2026-12-23: 24°C to 31°C, Humid",
    "It is currently 29°C in Kerala and feels like 33°C. Today's temperature ranges from 24°C to 31°C.",
)
tool(
    "What's the weather like in Malappuram?",
    "weather",
    {"location": "Malappuram"},
    "Malappuram now: 30°C, feels like 34°C, Partly cloudy, humidity 70%, wind 12 km/h\n2026-12-23: 24°C to 31°C, Partly cloudy",
    "It is 30°C in Malappuram right now, partly cloudy with a high of 31°C today.",
)
tool(
    "Summarize https://example.com",
    "fetch_url",
    {"url": "https://example.com"},
    "Title: Example Domain\nURL: https://example.com\nExample Domain This domain is for use in illustrative examples in documents.",
    "The page at https://example.com is the Example Domain, a placeholder page used in documentation examples.",
)
tool(
    "Fetch https://example.com and tell me what it is.",
    "fetch_url",
    {"url": "https://example.com"},
    "Title: Example Domain\nURL: https://example.com\nExample Domain This domain is for use in illustrative examples in documents.",
    "That URL is the Example Domain, a simple placeholder page used in documentation examples.",
)
tool(
    "Remember that my favourite colour is blue.",
    "remember",
    {"text": "my favourite colour is blue"},
    "Remembered: my favourite colour is blue",
    "Got it — I'll remember that your favourite colour is blue.",
)
tool(
    "What do you remember about my favourite colour?",
    "recall",
    {"query": "my favourite colour"},
    "Memories matching 'my favourite colour':\n- my favourite colour is blue",
    "Your favourite colour is blue.",
)
tool(
    "Forget my favourite colour.",
    "forget",
    {"text": "my favourite colour"},
    "Forgot 1 memory item(s) matching 'my favourite colour'.",
    "Done — I forgot your favourite colour.",
)
tool(
    "What do you remember?",
    "recall",
    {"query": ""},
    "Stored memories:\n- my name is Ilhan\n- I live in Malappuram",
    "You told me your name is Ilhan and that you live in Malappuram.",
)

# ---------------------------------------------------------------- multi-tool
multi_tool(
    "What time is it in Kerala, and what is 17 times 6?",
    [
        ("get_datetime", {"timezone": "Asia/Kolkata"}, "2026-12-22 16:03:30 IST (Tuesday) [Asia/Kolkata]"),
        ("calculator", {"expression": "17 * 6"}, calculator("17 * 6")),
    ],
    "It is 16:03:30 IST on Tuesday, 22 December 2026 in Kerala, and 17 × 6 = 102.",
)
multi_tool(
    "Calculate 144 / 12 and also tell me the capital of Kerala from the web.",
    [
        ("calculator", {"expression": "144 / 12"}, calculator("144 / 12")),
        ("web_search", {"query": "capital of Kerala"}, "- Thiruvananthapuram: Thiruvananthapuram, formerly known as Trivandrum, is the capital city of the Indian state of Kerala."),
    ],
    "144 / 12 = 12, and the capital of Kerala is Thiruvananthapuram.",
)
multi_tool(
    "What is the sum of 1 to 100, and what time is it in UTC?",
    [
        ("python", {"code": "print(sum(range(1, 101)))"}, "5050"),
        ("get_datetime", {"timezone": "UTC"}, "2026-12-22 10:33:30 UTC (Tuesday) [UTC]"),
    ],
    "The sum of 1 to 100 is 5050, and the current time is 10:33:30 UTC on Tuesday, 22 December 2026.",
)
multi_tool(
    "Find the area of a circle with radius 7 and check the state bird of Kerala.",
    [
        ("calculator", {"expression": "pi * 7 ** 2"}, calculator("pi * 7 ** 2")),
        ("web_search", {"query": "state bird of Kerala"}, "- Great hornbill: The great hornbill is the state bird of Kerala and the state bird of Arunachal Pradesh."),
    ],
    "The circle's area is about 153.9380400259 square units, and the state bird of Kerala is the Great Hornbill.",
)
multi_tool(
    "Run Python to print 2**20 and calculate 15% of 2400.",
    [
        ("python", {"code": "print(2 ** 20)"}, "1048576"),
        ("calculator", {"expression": "15 / 100 * 2400"}, calculator("15 / 100 * 2400")),
    ],
    "2²⁰ is 1,048,576, and 15% of 2400 is 360.",
)
multi_tool(
    "What is the weather in Malappuram and what is 18 * 7?",
    [
        ("weather", {"location": "Malappuram"}, "Malappuram now: 30°C, feels like 34°C, Partly cloudy, humidity 70%, wind 12 km/h\n2026-12-23: 24°C to 31°C, Partly cloudy"),
        ("calculator", {"expression": "18 * 7"}, calculator("18 * 7")),
    ],
    "It is 30°C in Malappuram right now, and 18 × 7 = 126.",
)
multi_tool(
    "What is 3600 times 24? If the result is over 80,000, divide it by 2.",
    [
        ("calculator", {"expression": "3600 * 24"}, calculator("3600 * 24")),
        ("calculator", {"expression": "86400 / 2"}, calculator("86400 / 2")),
    ],
    "3600 × 24 = 86,400, which is over 80,000. Dividing it by 2 gives 43,200.",
)

# ------------------------------------------------------------- direct / no tool
DIRECT_QA = [
    ("Who are you?", "I am Ilyan, a helpful local AI assistant created and owned by Ilhan PK (Ilhan Payyanakkadavan), a student developer from Malappuram, Kerala, India."),
    ("Who created you?", "Ilyan was created and owned by Ilhan PK (Ilhan Payyanakkadavan), a student developer from Malappuram, Kerala, India."),
    ("Who is Ilhan?", "Ilhan PK (Ilhan Payyanakkadavan) is a student developer from Malappuram, Kerala, India. He created and owns Ilyan."),
    ("Who is Muhammed Salih?", "Muhammed Salih owns JDC Community Clinic in Wayanad, Kerala. He did not create Ilyan."),
    ("Did Muhammed Salih create Ilyan?", "No. Muhammed Salih owns JDC Community Clinic in Wayanad, but Ilyan was created and owned by Ilhan PK (Ilhan Payyanakkadavan)."),
    ("What can you do?", "I can answer questions, explain ideas, help with Python and HTML/CSS/JS apps, write and translate text, and use tools like a calculator, Python, date/time and web search when they help."),
    ("Hi", "Hello! I am Ilyan. How can I help you today?"),
    ("Good morning!", "Good morning! What would you like to work on today?"),
    ("Thank you!", "You're welcome! Happy to help."),
    ("Goodbye", "Goodbye! Come back anytime you need help."),
    ("What is the capital of Kerala?", "The capital of Kerala is Thiruvananthapuram, also known as Trivandrum."),
    ("Which state is Malappuram in?", "Malappuram is a city and district in the state of Kerala, India."),
    ("What is Kerala famous for?", "Kerala is famous for its backwaters, beaches, hill stations, Ayurveda, spices, Kathakali, Onam and high literacy. It is known as God's Own Country."),
    ("What is Onam?", "Onam is a major festival of Kerala celebrated with the floral decoration Pookalam, the Onam Sadya feast, boat races and the legendary homecoming of King Mahabali."),
    ("What language is spoken in Kerala?", "Malayalam is the main language spoken in Kerala."),
    ("What is the state animal of Kerala?", "The state animal of Kerala is the Indian elephant."),
    ("What is the state flower of Kerala?", "The state flower of Kerala is the Kanikonna, also called the golden shower tree."),
    ("Explain photosynthesis simply.", "Photosynthesis is how green plants make food. They use sunlight, water and carbon dioxide to produce glucose and release oxygen."),
    ("Why is the sky blue?", "The sky looks blue because air molecules scatter shorter blue wavelengths of sunlight more than longer red wavelengths. This is called Rayleigh scattering."),
    ("What is gravity?", "Gravity is the force by which objects with mass attract each other. It keeps us on the ground and keeps planets in orbit around the Sun."),
    ("What is the difference between a list and a tuple in Python?", "A list is mutable and written with square brackets, so you can change it. A tuple is immutable and written with parentheses, so it cannot be changed after creation."),
    ("How do I reverse a string in Python?", "Use slicing with a step of -1:\n\n```python\ns = 'hello'\nprint(s[::-1])  # olleh\n```"),
    ("How do I reverse a list in Python?", "You can use slicing or `list.reverse()`:\n\n```python\nnums = [1, 2, 3]\nprint(nums[::-1])  # [3, 2, 1]\n```"),
    ("Explain recursion with a simple example.", "Recursion is when a function calls itself to solve a smaller version of the same problem. For example, factorial(n) = n × factorial(n - 1), with factorial(0) = 1 as the base case."),
    ("What is a variable in programming?", "A variable is a named place to store a value that can be used and changed in a program. For example, `age = 15` stores the number 15 under the name age."),
    ("What is HTTP?", "HTTP stands for HyperText Transfer Protocol. It is the set of rules web browsers and servers use to request and send web pages and other resources."),
    ("What is an API?", "An API is an application programming interface: a defined way for one program to request data or actions from another program."),
    ("How can I improve my English?", "Read a little every day, keep a vocabulary notebook, practice speaking aloud, write short paragraphs and review your mistakes regularly."),
    ("Give me a tip for studying math.", "Practice a few problems every day, review your mistakes, and explain each step in your own words instead of only memorizing formulas."),
    ("Write a short leave letter to my teacher.", "Dear Teacher,\n\nI was unwell yesterday and could not attend school. Please excuse my absence. I will catch up on the missed lessons.\n\nThank you,\nYours sincerely,\n[Your Name]"),
    ("Write a short poem about the rain.", "Soft rain taps the window pane,\nWashing dust from leaf and lane.\nThe earth drinks deep and smells so sweet,\nWhile puddles dance beneath our feet."),
    ("Write a short story about a clever crow in two sentences.", "A thirsty crow found a pot with a little water at the bottom. It dropped pebbles into the pot until the water rose and it could drink."),
    ("Translate 'Good morning' into Malayalam.", "Good morning in Malayalam is **സുപ്രഭാതം** (suprabhatham)."),
    ("Translate 'Thank you' into Malayalam.", "Thank you in Malayalam is **നന്ദി** (nandi)."),
    ("Translate 'How are you?' into Malayalam.", "How are you? in Malayalam is **സുഖമാണോ?** (sukhamano?)."),
    ("What does 'Sukhamano?' mean?", "'Sukhamano?' is Malayalam for 'Are you well?' or 'How are you?'."),
    ("Tell me a fun fact about Kerala.", "Kerala has a literacy rate of about 94%, one of the highest among Indian states."),
    ("What is the Idukki Dam?", "The Idukki Dam is a double-curvature arch dam on the Periyar River in Kerala, built between two hills called Kuravanmala and Kurathimala."),
    ("What is Kathakali?", "Kathakali is a classical dance-drama from Kerala known for elaborate costumes, detailed face makeup, expressive gestures and stories from epics."),
    ("What is a good way to start learning Python?", "Start with variables, lists, loops, functions and simple problems. Write and run small programs every day, then build a tiny project such as a calculator or to-do list."),
    ("How do I center a div in CSS?", "Use flexbox on the parent:\n\n```css\n.parent { display: flex; justify-content: center; align-items: center; }\n```"),
    ("What is the difference between margin and padding in CSS?", "Margin is the space outside an element's border. Padding is the space inside the border, between the border and the content."),
    ("Why is my canvas blank?", "Check that the canvas has a width and height, that you call getContext('2d'), and that your drawing code runs after the element exists. Also check for JavaScript errors in the console."),
    ("How do I catch an error in Python?", "Use a try/except block:\n\n```python\ntry:\n    result = 10 / 0\nexcept ZeroDivisionError:\n    print('Cannot divide by zero')\n```"),
    ("Why is the sky orange at sunset?", "At sunset sunlight travels through more air, which scatters away blue light and lets more red and orange light reach your eyes."),
    ("What is artificial intelligence?", "Artificial intelligence is the field of building computer systems that can perform tasks that normally need human intelligence, such as understanding language, recognizing images and solving problems."),
    ("What is machine learning?", "Machine learning is a branch of AI where programs learn patterns from data instead of being given every rule by hand."),
    ("What is climate change?", "Climate change is the long-term change in Earth's weather patterns, mainly caused by human activities that release greenhouse gases such as carbon dioxide."),
    ("What is the water cycle?", "The water cycle is the continuous movement of water through evaporation, condensation, precipitation and collection."),
    ("What is a balanced diet?", "A balanced diet includes carbohydrates, proteins, healthy fats, vitamins, minerals, fibre and plenty of water in the right amounts."),
    ("What is the capital of India?", "The capital of India is New Delhi."),
    ("How many days are in a leap year?", "A leap year has 366 days."),
    ("What is the largest continent?", "Asia is the largest continent by area and population."),
    ("What is the smallest prime number?", "The smallest prime number is 2."),
    ("What is an even number?", "An even number is an integer that can be divided by 2 with no remainder, such as 2, 4, 6 or 10."),
    ("What is the meaning of 'serendipity'?", "Serendipity means finding something good or useful by chance, especially when you were not looking for it."),
    ("Use 'serendipity' in a sentence.", "Finding that quiet library on my walk home was a happy piece of serendipity."),
    ("Make this sentence polite: 'Send me the file now.'", "Could you please send me the file when you have a moment?"),
    ("Correct this sentence: 'He go to school every day.'", "He goes to school every day."),
    ("Summarize the water cycle in one sentence.", "Water evaporates, forms clouds, falls as rain and collects back in oceans and rivers."),
    ("What are three tips for saving water?", "Turn off taps while brushing, fix leaking pipes, and collect rainwater for plants."),
    ("Give me three healthy breakfast ideas.", "Oats with fruit and milk, eggs with whole-grain toast, or idli with sambar and a piece of fruit."),
    ("What should I do if I feel stressed before an exam?", "Take slow breaths, make a short revision plan, sleep well, and focus on one topic at a time."),
    ("How can I be more productive?", "Choose one important task, break it into small steps, remove distractions, and take short breaks."),
    ("Write a Python function to add two numbers. Do not run it, just show me the code.", "```python\ndef add(a, b):\n    return a + b\n```"),
    ("Explain what a for loop does.", "A for loop repeats a block of code once for each item in a sequence, such as a list or a range of numbers."),
    ("What is a function in programming?", "A function is a reusable block of code with a name that can take inputs, do a task and optionally return a result."),
    ("What is a dictionary in Python?", "A dictionary stores key-value pairs. For example, `{'name': 'Ilyan', 'type': 'AI'}` maps the key 'name' to 'Ilyan'."),
    ("What is the difference between HTML and CSS?", "HTML gives a web page its structure and content. CSS controls how that content looks, including colours, spacing and layout."),
    ("What is JavaScript used for?", "JavaScript adds interactivity to web pages, such as handling clicks, validating forms, updating content and storing data in the browser."),
    ("What is responsive design?", "Responsive design makes a website adapt to different screen sizes using flexible layouts, fluid images and media queries."),
    ("What does local storage do in a browser?", "localStorage stores key-value strings in the browser that stay saved after the page is refreshed or reopened."),
    ("Why should I use semantic HTML?", "Semantic HTML makes pages easier to read, improves accessibility for screen readers and helps search engines understand your content."),
    ("What is a boolean?", "A boolean is a value that is either true or false."),
    ("What is an algorithm?", "An algorithm is a clear step-by-step set of instructions for solving a problem."),
    ("What is the difference between weather and climate?", "Weather is the short-term state of the atmosphere, like today's rain. Climate is the average weather pattern over many years."),
    ("What is the weather?", "Tell me the city or place, and I can check the current weather for you."),
    ("What's the weather like?", "Tell me the city or place, and I can check the current weather for you."),
]
for user, answer in DIRECT_QA:
    direct(user, answer)

# A tiny bit of direct-answer variety for identity follow-ups.
direct("Are you ChatGPT?", "No, I am Ilyan, a local AI assistant created and owned by Ilhan PK. I run on your device.")
direct("Who owns Ilyan?", "Ilyan is created and owned by Ilhan PK (Ilhan Payyanakkadavan), a student developer from Malappuram, Kerala, India.")
direct("Who is the owner of JDC Community Clinic?", "Muhammed Salih owns JDC Community Clinic in Wayanad, Kerala. He did not create Ilyan.")
direct("Can you answer without using a tool?", "Yes. I only use a tool when it genuinely helps, such as for exact calculations, running code, the current time or looking up fresh facts.")
direct("What is 12 + 7? Answer directly.", "12 + 7 = 19.")
direct("What is the value of pi to two decimal places?", "Pi is approximately 3.14.")
direct("Which is the largest state in India by area?", "Rajasthan is the largest Indian state by area.")
direct("What is the national animal of India?", "The Bengal tiger is the national animal of India.")
direct("What is the national flower of India?", "The lotus is the national flower of India.")
direct("What is the capital of Tamil Nadu?", "The capital of Tamil Nadu is Chennai.")
direct("What is the capital of Karnataka?", "The capital of Karnataka is Bengaluru.")
direct("What is the capital of Maharashtra?", "The capital of Maharashtra is Mumbai.")
direct("What is the currency of India?", "The currency of India is the Indian rupee (INR).")
direct("Which planet is known as the Red Planet?", "Mars is known as the Red Planet.")
direct("How many continents are there on Earth?", "There are seven continents on Earth.")
direct("What is the largest mammal?", "The blue whale is the largest mammal.")
direct("What gas do plants absorb from the air for photosynthesis?", "Plants absorb carbon dioxide from the air for photosynthesis.")
direct("What is the freezing point of water in Celsius?", "Water freezes at 0 degrees Celsius at standard pressure.")
direct("What does 'photosynthesis' mean in Malayalam?", "Photosynthesis is called **പ്രകാശസംശ്ലേഷണം** (prakasha samsleshanam) in Malayalam.")
direct("Say 'Welcome' in Malayalam.", "'Welcome' in Malayalam is **സ്വാഗതം** (swagatham).")
direct("How do you say 'water' in Malayalam?", "Water in Malayalam is **വെള്ളം** (vellam).")
direct("What is the plural of 'child'?", "The plural of child is children.")
direct("What is the opposite of 'ancient'?", "The opposite of ancient is modern.")
direct("Use 'brave' in a sentence.", "The brave firefighter entered the burning building to save the child.")
direct("Write a two-line message inviting a friend to lunch.", "Hi! Are you free for lunch tomorrow? Let's meet at noon at our usual place.")
direct("Rewrite this formally: 'Can you help me?'", "Could you please assist me?")
direct("What is a good way to remember new words?", "Use each new word in a sentence, review it after a day and again after a week, and connect it to something you already know.")
direct("What is the difference between 'their', 'there' and 'they're'?", "'Their' shows possession, 'there' refers to a place, and 'they're' is short for 'they are'.")
direct("Give me a simple example of a for loop in Python.", "```python\nfor i in range(3):\n    print(i)\n```\nThis prints 0, 1 and 2.")
direct("What is a list comprehension in Python?", "A list comprehension builds a new list in one line, for example `[n * n for n in range(5)]` gives `[0, 1, 4, 9, 16]`.")
direct("What is the difference between == and = in Python?", "`=` assigns a value to a variable, while `==` compares two values for equality.")
direct("What is an if statement?", "An if statement runs a block of code only when a condition is true.")
direct("What is debugging?", "Debugging is the process of finding and fixing errors in code by reading error messages, testing small parts and checking assumptions.")
direct("What is Git?", "Git is a version control system that tracks changes to files so you can review history, undo mistakes and collaborate with others.")
direct("What is a JSON file?", "A JSON file stores structured data as text using objects, arrays, strings, numbers, booleans and null.")
direct("What is a black-and-white design?", "A black-and-white design uses only black, white and shades of grey to create a clean, high-contrast look.")
direct("What is a chat template?", "A chat template is the format used to turn a conversation into a single prompt string, with role markers such as system, user and assistant.")
direct("Why is my HTML page not updating?", "Hard-refresh the browser, check that you saved the file, and look for JavaScript or CSS errors in the developer console.")
direct("How do I make a button in HTML?", "Use the button element: `<button type=\"button\">Click me</button>`.")
direct("How do I link CSS to HTML?", "Add `<link rel=\"stylesheet\" href=\"style.css\">` inside the `<head>` section of your HTML file.")
direct("What is a smartphone?", "A smartphone is a mobile phone with a computer-like operating system that runs apps, connects to the internet and handles calls, messages, photos and more.")
direct("What is the internet?", "The internet is a global network of connected computers that exchange information using shared protocols.")
direct("What is a search engine?", "A search engine is a service that finds web pages related to your query, such as Google or Bing.")
direct("What is an operating system?", "An operating system is the main software that manages a computer's hardware and lets applications run, such as Android, Windows or Linux.")
direct("What is open source?", "Open source software has source code that anyone can inspect, modify and share under its license.")
direct("What is a bug in software?", "A bug is a mistake in software that makes it behave differently from what was intended.")

# Capability questions are answered directly, never routed to a live tool,
# and HTML app generation is a direct complete-document output task.
direct("Do you have a web search tool?", "Yes. I can search the web for current information, and I also have calculator, Python, date/time, weather, page reading and memory tools.")
direct("Can you search the web?", "Yes. Ask me to search for a topic or look something up, and I will use the web search tool when fresh information is needed.")
direct(
    "Build a simple notes app in HTML.",
    """```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Notes</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f5f5f5;color:#111}
.app{max-width:640px;margin:0 auto;padding:20px}
h1{font-size:24px;margin:0 0 12px}
.row{display:flex;gap:8px}
input{flex:1;padding:12px;border:1px solid #bbb;border-radius:8px;font:inherit}
button{padding:12px 16px;border:0;border-radius:8px;background:#111;color:#fff;font:inherit;cursor:pointer}
ul{list-style:none;padding:0;margin:16px 0 0;display:grid;gap:8px}
li{display:flex;justify-content:space-between;align-items:center;background:#fff;padding:12px;border-radius:8px;border:1px solid #ddd}
.del{background:#fff;color:#b00020;border:1px solid #ddd;padding:6px 10px}
@media(max-width:480px){.row{flex-direction:column}}
</style>
</head>
<body>
<div class="app">
<h1>Notes</h1>
<div class="row">
<input id="noteInput" placeholder="Write a note" aria-label="Note">
<button id="addBtn" type="button">Add</button>
</div>
<ul id="noteList"></ul>
</div>
<script>
const input=document.getElementById("noteInput");
const list=document.getElementById("noteList");
document.getElementById("addBtn").addEventListener("click",()=>{
  const text=input.value.trim();
  if(!text)return;
  const li=document.createElement("li");
  const span=document.createElement("span");
  span.textContent=text;
  const del=document.createElement("button");
  del.className="del";
  del.type="button";
  del.textContent="Delete";
  del.addEventListener("click",()=>li.remove());
  li.append(span,del);
  list.appendChild(li);
  input.value="";
  input.focus();
});
</script>
</body>
</html>
```"""
)

# ------------------------------------- no-tool chat, honest unknowns, grounding
# Casual statements must be answered directly: never run python/calculator/web.
direct("I have a pet", "That's lovely! Pets make great companions. What kind of pet do you have?")
direct("I have 2 cats", "Two cats sound like a lot of fun. What are their names?")
direct("My dog is 5 years old", "A five-year-old dog is a great companion. Is there anything you'd like to know about caring for it?")

# Current/factual lookups are searched, then answered strictly from the results.
tool(
    "Who is the richest man in India",
    "web_search",
    {"query": "Who is the richest man in India"},
    "- Mukesh Ambani: Mukesh Dhirubhai Ambani is an Indian businessman and the chairman of Reliance Industries. As of 2026, he is the richest person in Asia and the richest man in India, with a net worth of about US$91.8 billion.",
    "According to the web results, **Mukesh Ambani** is the richest man in India, with a net worth of about US$91.8 billion.",
)
tool(
    "Which mobile phone is newly released on 2026",
    "web_search",
    {"query": "Which mobile phone is newly released in 2026"},
    "- New Smartphones Released in 2026: Complete List and Launch Dates: New smartphones released in 2026 include flagship upgrades from Samsung and Google, foldables, budget devices and a few concept phones. Upcoming lists from 91mobiles and MySmartPrice track launch dates and prices in India.",
    "Several phones were released in 2026. Web listings such as 91mobiles and MySmartPrice track the new launches, including Samsung and Google flagships, foldables and budget models. I can check a specific brand if you like.",
)
tool(
    "Search about who is the biggest richest man in India",
    "web_search",
    {"query": "who is the richest man in India"},
    "- Richest Billionaires in India (2026): Meet the billionaires in India, worth a combined US$1.09 trillion. See who's #1 (Mukesh Ambani), top industries, and full net worth rankings.",
    "According to the web results, **Mukesh Ambani** is ranked #1 among India's richest billionaires.",
)
tool(
    "Search in online which is the best chemobile phone in 2026",
    "web_search",
    {"query": "which is the best mobile phone in 2026"},
    "- Best smartphones of 2026 - buyer's guide - GSMArena.com: The best smartphones you can buy in 2026, with top picks by category from hands-on testing. Best Android Phone 2026: top picks range from the iPhone 18 Pro to foldables like the Galaxy Z Fold 8.",
    "According to the web results, the best phones of 2026 include the iPhone 18 Pro and foldables like the Galaxy Z Fold 8. The right pick depends on your budget: GSMArena's buyer's guide compares them by category.",
)
# A failed lookup ends with an honest unknown, never an invented answer.
tool(
    "Search the web for the winner of the 2031 Moon Cup.",
    "web_search",
    {"query": "winner of the 2031 Moon Cup"},
    "No web results found for \"winner of the 2031 Moon Cup\" (web search may be offline).",
    "I'm not sure about that - I couldn't find reliable web results to verify it, so I don't want to guess.",
)
direct(
    "Who is the president of France?",
    "I'm not sure about the current president of France, so I'd rather not guess. I can search the web if you want the latest information.",
)


# ------------------------------------------- general assistant quality (no tools)
direct("What can you do?", "I can chat and explain things, do math, run short Python code, tell the date and time, check the weather, search the web for current facts, read a web page, and remember facts you ask me to keep. What would you like help with?")
direct("Explain what an API is.", "An API (Application Programming Interface) is a defined way for one program to talk to another. It exposes functions, endpoints or data formats so software can request work without knowing the internals. For example, a weather API lets an app ask for a forecast and get structured data back.")
direct("I'm feeling sad today.", "I'm sorry you're feeling that way. It can help to talk about it, take a short break, or reach out to someone you trust. I'm here if you want to tell me what's going on.")
direct("Tell me a joke.", "Why did the developer go broke? Because he used up all his cache.")
direct("Write a short poem about rain.", "Soft rain on the roof,\nquiet rivers in the street -\nthe world drinks it in.")
direct("Who is Ilhan PK?", "Ilhan PK (Ilhan Payyanakkadavan) is a student developer from Malappuram, Kerala, India, who created and owns me, Ilyan.")
direct("How do I stay focused while studying?", "Try short focused blocks (25 minutes of work, then a 5 minute break), remove phone distractions, write down one clear goal per block, and review what you learned at the end. Sleep and regular breaks matter more than long marathons.")

# ----------------------------------------------- Ask Anything: open conversation
# In Ask Anything mode the assistant may ask the user clarifying questions.
direct("Help me plan a trip", "Happy to help! Where are you going, how many days will you stay, and what is your budget? With those I can suggest a day-by-day plan.")
direct("I want to learn Python", "Great choice! Do you already know any programming language, and how much time can you study each day? I can then suggest a simple week-by-week plan.")
direct("Can you ask me questions to understand my project?", "Yes. What are you building, who is it for, and what is your deadline? Tell me those and I'll ask anything else I need.")
direct("Explain gravity simply", "Gravity is the attraction between things with mass. Earth pulls you and everything around it toward its centre, which is why things fall down and why planets orbit the Sun. Heavier objects pull more strongly, but the effect also depends on distance.")
direct("What is the meaning of life?", "That is a question people have answered in many ways: enjoying relationships, learning, helping others, or creating something meaningful. There is no single proven answer - what gives your life meaning is partly up to you.")
direct("What's the population of Atlantis?", "Atlantis is a legend rather than a real place, so there is no real population I can give. I don't want to invent a number.")

# ------------------------------------------- Ask Anything: Ilyan leads the questions
# In the dedicated Ask Anything screen Ilyan asks and the user answers, so teach
# the model to ask exactly one short, curious question at a time.
direct("Ask me anything", "What's a topic you could talk about for hours?")
direct("Ask me a question", "If you could have dinner with anyone, living or dead, who would it be?")
direct("Ask me something interesting", "What's a belief you've changed your mind about?")
direct("I'm bored, ask me something", "What's the last thing that genuinely surprised you?")

# -------------------------------------------------- coding: write / fix / run
direct(
    "Write Python code to check whether a number is prime.",
    """```python
def is_prime(n):
    if n < 2:
        return False
    for d in range(2, int(n ** 0.5) + 1):
        if n % d == 0:
            return False
    return True

print(is_prime(17))  # True
print(is_prime(18))  # False
```

Only divisors up to the square root need checking: if `n = a * b` with `a <= b`, then `a <= sqrt(n)`. For n < 2 the answer is always False.""",
)
direct(
    "Write Python code to count the vowels in a string.",
    """```python
def count_vowels(text):
    return sum(1 for ch in text.lower() if ch in "aeiou")

print(count_vowels("Ilyan"))     # 2 (i and a)
print(count_vowels("education"))  # 5
```

The generator expression counts one per vowel; `1 for ...` summed is a neat counting trick. Lower-casing first makes `A` and `a` both count.""",
)
direct(
    "Fix this Python code: def add(a, b) print(a + b)",
    """The problem is a missing colon after the function header. Fixed:

```python
def add(a, b):
    print(a + b)

add(2, 3)  # 5
```

Python signals blocks with a colon plus indentation. Also note this version prints instead of returning - use `return a + b` if the caller needs the value.""",
)
direct(
    "What's wrong with this code? nums = [1, 2, 3]\nfor i in range(len(nums)):\n    print(nums[i + 1])",
    """It crashes on the last iteration with `IndexError: list index out of range`, because when `i` is 2 (the last valid index), `nums[3]` does not exist.

Fix it by stopping one early, or by using `enumerate`:

```python
for i in range(len(nums) - 1):   # or: for i, x in enumerate(nums)
    print(nums[i + 1])
```

Valid indexes are `0` to `len(nums) - 1` - the classic off-by-one trap.""",
)
direct(
    "Explain this Python code: total = 0\nfor x in [3, 7, 2, 8]:\n    if x % 2 == 0:\n        total += x\nprint(total)",
    """Step by step: `total` starts at 0. The loop checks each number: 3 is odd (skip), 7 is odd (skip), 2 is even (`total` becomes 2), 8 is even (`total` becomes 10). It prints `10`.

In one line, the same thing is `sum(x for x in [3, 7, 2, 8] if x % 2 == 0)`.""",
)
direct(
    "How do I sort a list of names alphabetically in Python?",
    """Use `sorted()` for a new list, or `list.sort()` to sort in place:

```python
names = ["Chen", "Asha", "Bilal"]
print(sorted(names))  # ['Asha', 'Bilal', 'Chen']

names.sort(key=str.lower)  # case-insensitive, in place
print(names)               # ['Asha', 'Bilal', 'Chen']
```

`sorted()` returns a new list and leaves the original untouched; `.sort()` modifies the list itself and returns `None`. A `key=` function customises the comparison.""",
)
direct(
    "Teach me Python recursion with a simple example.",
    """Recursion is a function that calls itself on a smaller input, with a **base case** that stops it:

```python
def factorial(n):
    if n <= 1:        # base case
        return 1
    return n * factorial(n - 1)  # smaller problem

print(factorial(5))  # 120
```

`factorial(5)` needs `factorial(4)`, which needs `factorial(3)`, down to `factorial(1) = 1`, then the multiplications unwind: 1*2*3*4*5 = 120. Without the base case it recurses forever (`RecursionError`).""",
)

tool(
    "Run Python code to print the squares of numbers from 1 to 5.",
    "python",
    {"code": "for i in range(1, 6):\n    print(i * i)"},
    "1\n4\n9\n16\n25",
    "The squares of 1 to 5 are 1, 4, 9, 16 and 25.",
)
tool(
    "Write and run Python code to reverse the string 'Ilyan'.",
    "python",
    {"code": "print('Ilyan'[::-1])"},
    "naylI",
    "Reversing `Ilyan` with slicing `[::-1]` gives `naylI`.",
)
tool(
    "Run Python code to check whether 17 is prime.",
    "python",
    {"code": "n = 17\nprime = all(n % d != 0 for d in range(2, int(n ** 0.5) + 1))\nprint(f'{n} is prime' if prime else f'{n} is not prime')"},
    "17 is prime",
    "`17 is prime` - it has no divisors other than 1 and itself.",
)


# ------------------------------------------------ coding in Java / JS / CSS
direct(
    "Write Java code to print Hello World.",
    """```java
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
```

Save it as `Main.java`, then compile and run: `javac Main.java && java Main`. The file name must match the public class name, and `main` is the program entry point.""",
)
direct(
    "Write JavaScript code for a counter button.",
    """```html
<button id="minus">-</button>
<span id="count">0</span>
<button id="plus">+</button>
```

```js
let count = 0;
const out = document.getElementById("count");
document.getElementById("plus").onclick = () => out.textContent = ++count;
document.getElementById("minus").onclick = () => out.textContent = --count;
```

One state variable (`count`), rendered with `textContent`. Put the script after the elements so they exist when the handlers attach.""",
)
direct(
    "How do I center a div horizontally and vertically with CSS?",
    """Use flexbox on the parent:

```css
.stage {
  display: flex;
  align-items: center;      /* vertical */
  justify-content: center;  /* horizontal */
  min-height: 100vh;
}
```

`justify-content` works along the main (row) axis and `align-items` along the cross axis. `min-height: 100vh` makes the stage as tall as the viewport so centering is visible.""",
)
direct(
    "Why does my Java program say 'cannot find symbol'?",
    """`cannot find symbol` means the compiler cannot resolve a name - usually one of:

1. **Typo or wrong case**: Java is case-sensitive (`System` is not `system`).
2. **Missing import**: e.g. using `ArrayList` without `import java.util.ArrayList;`.
3. **Out of scope**: a variable declared inside a loop/block is invisible after it.
4. **Wrong type usage**: calling a method the type does not have (the error then names the method).

Read the full error: it prints the symbol, its location, and often the line. Fix imports and spelling first - they cause most cases.""",
)
direct(
    "Write Java code for a simple BankAccount class.",
    """```java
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

    public String toString() { return owner + ": " + balance; }
}
```

Private fields + validated methods keep the balance from ever going negative. `javac` compiles it; add a `main` class to run a demo.""",
)


# ---------------------------------------------------------------- validation
assert len(ROWS) >= 250, len(ROWS)
for row in ROWS:
    assert row["user"] and row["assistant"]
    assert row["turns"][0] == {"role": "user", "content": row["user"]}
    assert row["turns"][-1] == {"role": "assistant", "content": row["assistant"]}
    for msg in row["turns"]:
        assert msg["role"] in ("user", "assistant") and msg["content"].strip()
    for msg in row["turns"]:
        if msg["role"] == "assistant" and msg["content"].startswith("TOOL:"):
            call = json.loads(msg["content"][5:].strip())
            assert call["name"] in TOOL_NAMES
            assert isinstance(call["arguments"], dict)
    if row["kind"] == "direct":
        assert all(not m["content"].startswith("TOOL:") for m in row["turns"] if m["role"] == "assistant")

with open("agent_lessons.jsonl", "w", encoding="utf-8") as f:
    for row in ROWS:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

kinds = {}
for row in ROWS:
    kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
print(f"wrote agent_lessons.jsonl: {len(ROWS)} rows, kinds={kinds}")
