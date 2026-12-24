"""Generate python.jsonl: Ilyan's Python-mastery lessons.

Run:  python tools/gen_python.py
The lessons are plain user/assistant pairs and are rehearsed in every training
batch alongside data.jsonl, kerala.jsonl and math.jsonl.
"""
import json
import os

OUT = os.environ.get("PYTHON_LESSONS", "python.jsonl")

L = []


def add(q, a):
    L.append((q.strip(), a.strip()))


# ------------------------------------------------------------------ identity
add("Are you good at Python?", r'''Yes. Python is my strongest language. I can explain the basics, write clean functions and classes, use the standard library, debug errors, test code, and help with async, data science and automation. Show me a problem and I will write working Python for it.''')
add("Can you write Python code?", r'''Yes. Tell me what you want the program to do, and I will write complete Python code with a short explanation. I can also fix code, explain an error, or improve an existing script.''')
add("What is your best programming language?", r'''Python. I am strongest at Python, but I also know JavaScript, HTML, CSS, Node.js, PHP, Java and Kotlin.''')
add("Teach me Python.", r'''Start with these steps:

1. Install Python 3 and run `python --version`.
2. Learn variables, `print`, `input`, numbers, strings, lists, dicts and `if`/`for`/`while`.
3. Learn functions, files and exceptions.
4. Learn classes, modules and the standard library.
5. Build small projects: calculator, to-do list, file renamer, web scraper.
6. Practise every day and read error messages carefully.

Ask me for a lesson on any step and I will explain it with code.''')
add("How do I become a Python master?", r'''Write code every day, read other people's code, and finish small projects. Master the core language first: data types, functions, classes, exceptions, iterators, generators, decorators and context managers. Then learn the standard library, testing with pytest, type hints, async, and profiling. Learn one library for your field (pandas, FastAPI, Django, numpy) and contribute to open source.''')
add("What is Python?", r'''Python is a high-level, general-purpose programming language created by Guido van Rossum and first released in 1991. It is known for readable syntax, a huge standard library, and a large ecosystem for web development, automation, data science, AI and scripting.''')
add("Who created Python?", r'''Python was created by Guido van Rossum. The first version was released in 1991. The name comes from the comedy group Monty Python, not the snake.''')
add("What is Python used for?", r'''Python is used for web backends (Django, Flask, FastAPI), automation and scripting, data analysis (pandas, numpy), machine learning (PyTorch, scikit-learn), web scraping, testing, DevOps and education.''')
add("Is Python easy to learn?", r'''Yes, Python is one of the easiest languages to start with because the syntax is close to English. Mastery still takes practice: focus on problem solving, not just memorising syntax.''')
add("Why is Python so popular?", r'''It is readable, free, cross-platform, and has a massive ecosystem of libraries and a friendly community. It is also the main language of AI and data science.''')
add("Is Python good for AI?", r'''Yes. Python is the main language for AI and machine learning. PyTorch, TensorFlow, scikit-learn, Hugging Face Transformers, numpy and pandas all have first-class Python support.''')
add("What is the Zen of Python?", r'''The Zen of Python is a short collection of design principles. Run `import this` in Python to read it. Its main ideas are: beautiful is better than ugly, explicit is better than implicit, simple is better than complex, readability counts, and errors should never pass silently.''')
add("What is PEP 8?", r'''PEP 8 is Python's official style guide. It recommends 4-space indentation, `snake_case` for functions and variables, `PascalCase` for classes, `UPPER_CASE` for constants, lines up to 79-88 characters, and spaces around operators. Tools such as `ruff` and `black` enforce it automatically.''')
add("What is CPython?", r'''CPython is the reference implementation of Python, written in C. When people say "Python", they usually mean CPython. Other implementations include PyPy (JIT), Jython (JVM) and MicroPython (microcontrollers).''')
add("Is Python compiled or interpreted?", r'''Python is usually described as interpreted, but CPython first compiles source code to bytecode, then the Python virtual machine executes that bytecode. PyPy can JIT-compile hot code to machine code.''')
add("Is Python slow?", r'''Pure Python is slower than C or Rust, but most heavy work is done by C extensions such as numpy and PyTorch. For speed: use the right data structures, avoid needless loops, use built-ins and comprehensions, profile with cProfile, and move hot paths to numpy, Cython or Rust.''')
add("What is the difference between Python 2 and Python 3?", r'''Python 3 is the current version. It uses `print()` as a function, `/` for true division and `//` for floor division, has better Unicode support, and is the only version supported today. Python 2 reached end of life in 2020.''')
add("How do I run a Python file?", r'''Open a terminal in the file's folder and run:

```bash
python script.py
```

On some systems the command is `python3`. You can also run it from an IDE.''')
add("How do I start the Python REPL?", r'''Run `python` or `python3` in a terminal. You will get the `>>>` prompt, where you can type expressions and see results immediately. Type `exit()` or press Ctrl-D to leave.''')
add("How do I install Python?", r'''Download it from https://www.python.org/downloads/ or use your system package manager. On Windows, tick "Add Python to PATH" during installation. Verify with `python --version`.''')
add("What is pip?", r'''`pip` is Python's package installer. It downloads packages from PyPI. Examples:

```bash
pip install requests
pip install -r requirements.txt
pip list
pip uninstall requests
```''')
add("How do I install a package?", r'''Use pip inside your virtual environment:

```bash
pip install requests
```

Then import it in Python with `import requests`.''')
add("What is a virtual environment?", r'''A virtual environment is an isolated Python installation with its own packages. It keeps project dependencies separate and prevents version conflicts.''')
add("How do I create a virtual environment?", r'''```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
```''')
add("What is requirements.txt?", r'''It lists the packages a project needs, one per line, for example:

```text
requests==2.32.3
pandas>=2.0
```

Install them with `pip install -r requirements.txt`, and create the file with `pip freeze > requirements.txt`.''')
add("What is pyproject.toml?", r'''`pyproject.toml` is the modern standard configuration file for Python projects. It stores build-system settings, project metadata, dependencies and tool configuration for black, ruff, pytest and mypy.''')
add("What is a module?", r'''A module is a single `.py` file that can be imported. For example, `math.py` can be imported with `import math`. Modules help organise code into reusable pieces.''')
add("What is a package?", r'''A package is a folder of modules with an `__init__.py` file (or a namespace package without one). Packages let you group related modules, for example `myapp/models/user.py`.''')
add("What is __name__ == '__main__'?", r'''It checks whether the file is being run directly rather than imported. Code inside the block runs only when you execute the file:

```python
def main():
    print("running")

if __name__ == "__main__":
    main()
```''')
add("How do I check the Python version?", r'''From the terminal: `python --version`. From inside Python:

```python
import sys
print(sys.version)
```''')
add("What is a docstring?", r'''A docstring is a string at the start of a module, function or class that documents it:

```python
def add(a, b):
    """Return the sum of a and b."""
    return a + b
```

Access it with `help(add)` or `add.__doc__`.''')
add("What is a type hint?", r'''A type hint documents the expected types. Python does not enforce them at runtime, but tools like mypy can check them:

```python
def greet(name: str, times: int = 1) -> str:
    return (f"Hello, {name}! " * times).strip()

numbers: list[int] = [1, 2, 3]
maybe: str | None = None
```''')
add("What is mypy?", r'''mypy is a static type checker for Python. It reads your type hints and reports mismatches before you run the code. Install it with `pip install mypy` and run `mypy your_file.py`.''')
add("What is ruff?", r'''ruff is a very fast Python linter and formatter written in Rust. It catches unused imports, undefined names, style issues and many bugs. Run `ruff check .` and `ruff format .`.''')
add("What is black?", r'''black is an opinionated Python code formatter. It rewrites your files into one consistent style, so you stop arguing about formatting. Run `black .`. ruff format is a fast alternative.''')
add("Which editor should I use for Python?", r'''VS Code with the Python extension is a great free choice. PyCharm is excellent for larger projects. Both give autocomplete, debugging, testing and linting. Choose one and learn its debugger.''')

# ------------------------------------------------------------------- basics
add("How do I print hello world in Python?", r'''```python
print("Hello, world!")
```''')
add("How do I take user input in Python?", r'''```python
name = input("What is your name? ")
print(f"Hello, {name}!")
```

`input()` always returns a string. Convert it when needed: `age = int(input("Age: "))`.''')
add("How do I convert a string to an integer?", r'''```python
number = int("42")
```

Use `float("3.14")` for decimals, `str(42)` for the reverse, and wrap conversions in `try/except ValueError` when the input may be invalid.''')
add("How do I format a string in Python?", r'''Use f-strings:

```python
name = "Ilhan"
score = 95.5
print(f"{name} scored {score:.1f}%")
print(f"{name:>10}")   # right-aligned
print(f"{score:08.2f}")  # zero-padded
```''')
add("What are the basic data types in Python?", r'''The main built-in types are `int`, `float`, `str`, `bool`, `None`, `list`, `tuple`, `dict`, `set`, `bytes` and `complex`. Use `type(x)` to inspect a value.''')
add("What is the difference between a list and a tuple?", r'''A list is mutable and written with square brackets: `[1, 2, 3]`. A tuple is immutable and written with parentheses: `(1, 2, 3)`. Tuples are hashable when their items are hashable, so they can be dictionary keys. Use tuples for fixed records and lists for changing collections.''')
add("What is a dictionary in Python?", r'''A dictionary stores key-value pairs:

```python
user = {"name": "Ilhan", "age": 20}
print(user["name"])
user["city"] = "Malappuram"
```

Keys must be hashable. Lookups are fast on average O(1).''')
add("What is a set in Python?", r'''A set is an unordered collection of unique, hashable values:

```python
seen = {1, 2, 3}
seen.add(4)
print(2 in seen)  # True
```

Sets are great for membership tests and removing duplicates.''')
add("How do I add items to a list?", r'''```python
items = [1, 2]
items.append(3)        # add one item
items.extend([4, 5])   # add many
items.insert(0, 0)     # insert at index
print(items)           # [0, 1, 2, 3, 4, 5]
```''')
add("How do I remove items from a list?", r'''```python
items = ["a", "b", "c"]
items.remove("b")   # by value, raises ValueError if missing
last = items.pop()  # by index, returns the item
del items[0]        # by index
items.clear()       # remove everything
```''')
add("How do I sort a list in Python?", r'''```python
numbers = [3, 1, 2]
numbers.sort()              # in place
ordered = sorted(numbers, reverse=True)  # new list
```

`sorted()` works on any iterable.''')
add("How do I sort a list by a key?", r'''```python
people = [("Ilhan", 20), ("Salih", 31)]
by_age = sorted(people, key=lambda p: p[1])

words = ["bb", "a", "ccc"]
by_length = sorted(words, key=len)
```''')
add("How do I reverse a list or string in Python?", r'''```python
items = [1, 2, 3]
items.reverse()       # in place
reversed_items = items[::-1]

text = "hello"
print(text[::-1])     # "olleh"
```''')
add("How does list slicing work?", r'''Slicing uses `start:stop:step`, where `stop` is excluded:

```python
a = [0, 1, 2, 3, 4, 5]
a[1:4]   # [1, 2, 3]
a[:3]    # [0, 1, 2]
a[3:]    # [3, 4, 5]
a[::2]   # [0, 2, 4]
a[::-1]  # reversed
```''')
add("How do I copy a list in Python?", r'''```python
a = [1, 2, 3]
b = a.copy()      # shallow copy
c = a[:]          # shallow copy
```

For nested structures use `copy.deepcopy(a)`; a shallow copy still shares inner objects.''')
add("How do I merge two lists in Python?", r'''```python
a = [1, 2]
b = [3, 4]
print(a + b)          # [1, 2, 3, 4]
a.extend(b)           # in place
print([*a, *b])       # unpacking
```''')
add("How do I merge two dictionaries in Python?", r'''```python
a = {"x": 1}
b = {"y": 2}
merged = {**a, **b}
merged2 = a | b        # Python 3.9+
```

Later keys win. Use `a.update(b)` to modify `a` in place.''')
add("How do I remove duplicates from a list?", r'''To keep order:

```python
items = [3, 1, 3, 2, 1]
unique = list(dict.fromkeys(items))  # [3, 1, 2]
```

If order does not matter, `list(set(items))` is fine.''')
add("How do I count occurrences in a list?", r'''Use `collections.Counter`:

```python
from collections import Counter
counts = Counter(["a", "b", "a"])
print(counts["a"])        # 2
print(counts.most_common(1))
```''')
add("How do I check if a key exists in a dictionary?", r'''```python
user = {"name": "Ilhan"}
if "name" in user:
    print(user["name"])
```

Use `user.get("age", 0)` when you want a default instead of a KeyError.''')
add("How do I iterate over a dictionary?", r'''```python
user = {"name": "Ilhan", "city": "Malappuram"}
for key in user:
    print(key)

for key, value in user.items():
    print(key, value)

for value in user.values():
    print(value)
```''')
add("How do I get a default value from a dictionary?", r'''```python
user = {"name": "Ilhan"}
print(user.get("age", 0))  # 0
```

`setdefault` inserts the default when the key is missing: `user.setdefault("age", 0)`.''')
add("What is a list comprehension?", r'''A list comprehension builds a list in one readable expression:

```python
squares = [x * x for x in range(5)]
evens = [x for x in range(10) if x % 2 == 0]
pairs = [(x, y) for x in range(2) for y in range(2)]
```

Use a normal loop when the logic becomes hard to read.''')
add("What is a dictionary comprehension?", r'''```python
squares = {x: x * x for x in range(5)}
words = ["a", "bb"]
lengths = {w: len(w) for w in words}
```''')
add("What is a generator expression?", r'''It is like a list comprehension with parentheses, but it produces items lazily:

```python
total = sum(x * x for x in range(1_000_000))
```

This uses almost no memory because values are produced one at a time.''')
add("What is the difference between == and is?", r'''`==` compares values; `is` compares object identity. Use `is` for `None`, `True` and `False`, and `==` for numbers, strings and containers:

```python
a = [1, 2]
b = [1, 2]
a == b   # True
a is b   # False
x is None  # correct
```''')
add("What is truthiness in Python?", r'''Empty containers, `0`, `0.0`, `""`, `None` and `False` are falsy. Everything else is truthy. So `if items:` means "if the list is not empty".''')
add("What is None in Python?", r'''`None` is the single null value. It means "no value". Compare it with `is None`. Functions without an explicit `return` return `None`.''')
add("What is the difference between / and // in Python?", r'''`/` is true division and returns a float: `7 / 2 == 3.5`. `//` is floor division: `7 // 2 == 3`. Use `%` for the remainder.''')
add("What does the percent sign do in Python?", r'''`%` is the modulo operator and returns the remainder: `10 % 3 == 2`. It is often used to test even/odd (`n % 2 == 0`) and to wrap around indexes.''')
add("What is the walrus operator?", r'''`:=` assigns a value inside an expression:

```python
while (line := file.readline()):
    print(line)
```

It is useful when you need both the value and the test in one place.''')
add("What is the match statement in Python?", r'''`match`/`case` is structural pattern matching, added in Python 3.10:

```python
def describe(value):
    match value:
        case 0:
            return "zero"
        case int(n) if n > 0:
            return "positive"
        case [x, y]:
            return f"pair {x}, {y}"
        case _:
            return "something else"
```''')
add("How do I use enumerate in Python?", r'''`enumerate` gives both the index and the value:

```python
for i, name in enumerate(["a", "b"], start=1):
    print(i, name)
```''')
add("How do I use zip in Python?", r'''`zip` pairs items from several iterables:

```python
names = ["Ilhan", "Salih"]
ages = [20, 31]
for name, age in zip(names, ages):
    print(name, age)
```

`zip` stops at the shortest input.''')
add("How do I unpack values in Python?", r'''```python
point = (3, 4)
x, y = point

first, *rest = [1, 2, 3, 4]
a, b = b, a  # swap
```''')
add("How do I swap two variables in Python?", r'''```python
a, b = 1, 2
a, b = b, a
print(a, b)  # 2 1
```''')
add("How do I use *args and **kwargs?", r'''`*args` collects extra positional arguments as a tuple; `**kwargs` collects extra keyword arguments as a dict:

```python
def show(*args, **kwargs):
    print(args)
    print(kwargs)

show(1, 2, name="Ilhan")
```''')
add("What is the mutable default argument pitfall?", r'''Never use a mutable default such as `[]` or `{}` directly, because it is shared between calls:

```python
def bad(item, items=[]):
    items.append(item)
    return items

def good(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```''')
add("What is a lambda in Python?", r'''A lambda is a small anonymous function:

```python
add = lambda a, b: a + b
print(add(2, 3))

people.sort(key=lambda p: p["age"])
```

Use a normal `def` when the function has more than one expression.''')
add("How do I use map and filter in Python?", r'''```python
numbers = [1, 2, 3, 4]
doubled = list(map(lambda x: x * 2, numbers))
evens = list(filter(lambda x: x % 2 == 0, numbers))
```

Comprehensions are usually more readable: `[x * 2 for x in numbers]`.''')
add("How do I use reduce in Python?", r'''`reduce` folds an iterable into one value:

```python
from functools import reduce
product = reduce(lambda a, b: a * b, [1, 2, 3, 4], 1)
```

For sums prefer the built-in `sum()`.''')
add("What is a closure in Python?", r'''A closure is a nested function that remembers variables from its enclosing scope:

```python
def make_counter():
    count = 0
    def counter():
        nonlocal count
        count += 1
        return count
    return counter
```''')
add("What is a decorator in Python?", r'''A decorator wraps a function to add behaviour without changing its body:

```python
import functools

def logged(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print("calling", func.__name__)
        return func(*args, **kwargs)
    return wrapper

@logged
def add(a, b):
    return a + b
```''')
add("What is a generator in Python?", r'''A generator produces values lazily with `yield`:

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

for value in countdown(3):
    print(value)
```

Generators are memory-efficient for large or infinite sequences.''')
add("What is the difference between an iterator and an iterable?", r'''An iterable can produce an iterator, for example a list. An iterator keeps state and returns the next item with `next()`, then raises `StopIteration` when done. Generators are iterators.''')
add("What is a context manager in Python?", r'''A context manager sets something up and cleans it up automatically with `with`:

```python
with open("data.txt", encoding="utf-8") as f:
    text = f.read()
```

The file is closed even if an exception happens.''')
add("How do I write a context manager in Python?", r'''Use `contextlib.contextmanager`:

```python
from contextlib import contextmanager

@contextmanager
def timer():
    import time
    start = time.perf_counter()
    try:
        yield
    finally:
        print("elapsed", time.perf_counter() - start)
```''')
add("How do I handle exceptions in Python?", r'''```python
try:
    value = int("abc")
except ValueError as e:
    print("bad number:", e)
except (TypeError, KeyError):
    print("other error")
else:
    print("no error")
finally:
    print("always runs")
```''')
add("How do I raise an exception in Python?", r'''```python
def divide(a, b):
    if b == 0:
        raise ValueError("b must not be zero")
    return a / b
```

Raise specific exceptions and include a useful message.''')
add("How do I create a custom exception?", r'''```python
class InsufficientFunds(Exception):
    pass

def withdraw(balance, amount):
    if amount > balance:
        raise InsufficientFunds("not enough money")
    return balance - amount
```''')
add("What is EAFP in Python?", r'''EAFP means "easier to ask for forgiveness than permission": try the operation and catch the exception, instead of checking every condition first. It is often more Pythonic and avoids race conditions:

```python
try:
    value = data["key"]
except KeyError:
    value = default
```''')
add("How do I read a file in Python?", r'''```python
with open("data.txt", encoding="utf-8") as f:
    text = f.read()

with open("data.txt", encoding="utf-8") as f:
    for line in f:
        print(line.rstrip())
```

Always specify the encoding.''')
add("How do I write a file in Python?", r'''```python
with open("out.txt", "w", encoding="utf-8") as f:
    f.write("hello\n")

with open("out.txt", "a", encoding="utf-8") as f:
    f.write("more\n")
```

`w` overwrites, `a` appends.''')
add("How do I read and write JSON in Python?", r'''```python
import json

with open("data.json", encoding="utf-8") as f:
    data = json.load(f)

with open("out.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
```

Use `json.loads()` and `json.dumps()` for strings.''')
add("How do I read a CSV file in Python?", r'''```python
import csv

with open("data.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        print(row["name"], row["age"])
```

For larger data use pandas: `pd.read_csv("data.csv")`.''')
add("What is pathlib?", r'''`pathlib` is the modern object-oriented way to work with paths:

```python
from pathlib import Path

p = Path("data") / "file.txt"
print(p.exists(), p.suffix, p.stem)
p.parent.mkdir(parents=True, exist_ok=True)
```''')
add("How do I list files in a directory?", r'''```python
from pathlib import Path

for path in Path(".").glob("*.py"):
    print(path)

for path in Path(".").iterdir():
    print(path)
```

Use `rglob("*.py")` for recursive search.''')
add("How do I run a shell command from Python?", r'''```python
import subprocess

result = subprocess.run(
    ["ls", "-la"],
    capture_output=True,
    text=True,
    check=True,
)
print(result.stdout)
```

Avoid `shell=True` with untrusted input.''')
add("How do I parse command-line arguments in Python?", r'''Use `argparse`:

```python
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("name")
parser.add_argument("--times", type=int, default=1)
args = parser.parse_args()
print(args.name * args.times)
```''')
add("How do I use regular expressions in Python?", r'''```python
import re

text = "Order 42 and 7"
numbers = re.findall(r"\d+", text)
match = re.search(r"Order (\d+)", text)
if match:
    print(match.group(1))
```''')
add("How do I get the current date and time in Python?", r'''```python
from datetime import datetime, date

now = datetime.now()
print(now.strftime("%Y-%m-%d %H:%M:%S"))
print(date.today())
```''')
add("How do I sleep in Python?", r'''```python
import time
time.sleep(2)  # seconds
```

For async code use `await asyncio.sleep(2)`.''')
add("How do I generate a random number in Python?", r'''```python
import random
print(random.randint(1, 10))
print(random.choice(["a", "b"]))
```

For passwords or security tokens use `secrets`, not `random`.''')
add("How do I use math functions in Python?", r'''```python
import math
print(math.sqrt(16))
print(math.pi)
print(math.floor(3.7), math.ceil(3.2))
print(math.isclose(0.1 + 0.2, 0.3))
```''')
add("How do I round a number in Python?", r'''`round(2.675, 2)` uses banker's rounding and floating point can surprise you. For money use `Decimal`:

```python
from decimal import Decimal, ROUND_HALF_UP
price = Decimal("2.675").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```''')
add("What is collections.Counter?", r'''`Counter` counts hashable items:

```python
from collections import Counter
c = Counter("banana")
print(c["a"])          # 3
print(c.most_common(2))
```''')
add("What is defaultdict?", r'''`defaultdict` creates a default value for missing keys:

```python
from collections import defaultdict
groups = defaultdict(list)
groups["python"].append("Ilyan")
print(groups["missing"])  # []
```''')
add("What is deque?", r'''`collections.deque` is a double-ended queue with fast appends and pops on both sides:

```python
from collections import deque
q = deque([1, 2])
q.append(3)
q.appendleft(0)
print(q.popleft())
```''')
add("How do I use itertools in Python?", r'''```python
import itertools

print(list(itertools.chain([1, 2], [3])))
print(list(itertools.combinations([1, 2, 3], 2)))
print(list(itertools.product("ab", repeat=2)))
print(list(itertools.islice(itertools.count(), 5)))
```''')
add("How do I cache a function in Python?", r'''Use `functools.lru_cache` for pure functions:

```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```''')
add("How do I use functools.partial?", r'''`partial` fixes some arguments of a function:

```python
from functools import partial

def power(base, exp):
    return base ** exp

square = partial(power, exp=2)
print(square(5))  # 25
```''')
add("How do I measure execution time in Python?", r'''```python
import time
start = time.perf_counter()
# code here
print(time.perf_counter() - start)
```

For small snippets use `python -m timeit`. For profiling use `cProfile`.''')
add("How do I use environment variables in Python?", r'''```python
import os
token = os.getenv("API_TOKEN")
debug = os.getenv("DEBUG", "0") == "1"
```

Never hard-code secrets in source files.''')
add("How do I format decimals and alignment with f-strings?", r'''```python
value = 3.14159
print(f"{value:.2f}")    # 3.14
print(f"{value:10.2f}")  # right aligned
print(f"{'left':<10}|")
print(f"{255:02x}")      # ff
```''')
add("How do I split and join strings in Python?", r'''```python
parts = "a,b,c".split(",")     # ['a', 'b', 'c']
text = "-".join(parts)          # 'a-b-c'
lines = "a\nb".splitlines()
```''')
add("How do I strip or replace text in Python?", r'''```python
text = "  hello  "
print(text.strip())
print(text.replace("hello", "hi"))
print("abc".startswith("a"), "abc".endswith("c"))
```''')
add("How do I convert a list to a string in Python?", r'''```python
items = [1, 2, 3]
print(", ".join(map(str, items)))  # "1, 2, 3"
```''')
add("How do I convert a string to a list in Python?", r'''```python
text = "a b c"
print(text.split())        # ['a', 'b', 'c']
print(list("abc"))         # ['a', 'b', 'c']
```''')
add("How do I find common elements in two lists?", r'''```python
a = [1, 2, 3]
b = [2, 3, 4]
print(list(set(a) & set(b)))  # [2, 3]
```''')
add("How do I turn two lists into a dictionary?", r'''```python
keys = ["name", "city"]
values = ["Ilhan", "Malappuram"]
print(dict(zip(keys, values)))
```''')
add("How do I iterate in reverse in Python?", r'''```python
for x in reversed([1, 2, 3]):
    print(x)
```''')
add("How do I loop over two lists at once?", r'''Use `zip`:

```python
for name, age in zip(names, ages):
    print(name, age)
```''')
add("How do I break out of nested loops in Python?", r'''Put the loops in a function and `return`, or use a flag:

```python
def find(matrix, target):
    for row in matrix:
        for value in row:
            if value == target:
                return True
    return False
```''')
add("What does the else clause on a loop do?", r'''The `else` block runs only if the loop finished without `break`:

```python
for n in numbers:
    if n < 0:
        break
else:
    print("all numbers are non-negative")
```''')
add("How do I write an infinite loop in Python?", r'''```python
while True:
    command = input("> ")
    if command == "quit":
        break
```''')
add("What does pass do in Python?", r'''`pass` does nothing. It is a placeholder where syntax requires a statement:

```python
class Todo:
    pass
```''')
add("How do I use assert in Python?", r'''`assert condition, message` raises `AssertionError` when the condition is false. Use it for internal sanity checks and tests, not for validating user input, because assertions are disabled with `python -O`.''')
add("How do I catch multiple exceptions?", r'''```python
try:
    risky()
except (ValueError, TypeError) as e:
    print("failed:", e)
```''')
add("How do I get the message from an exception?", r'''```python
try:
    int("abc")
except ValueError as e:
    print(str(e))
```''')
add("How do I re-raise an exception?", r'''Use a bare `raise` inside an `except` block to keep the original traceback:

```python
try:
    risky()
except ValueError:
    log_error()
    raise
```''')
add("What does finally do in Python?", r'''The `finally` block always runs, whether an exception happened or not. Use it to release resources.''')
add("What is contextlib.suppress?", r'''It ignores specific exceptions:

```python
import os
from contextlib import suppress

with suppress(FileNotFoundError):
    os.remove("missing.txt")
```''')
add("How do I use global and nonlocal?", r'''`global` lets a function rebind a module-level variable; `nonlocal` rebinds a variable in the enclosing function. Prefer passing values and returning results instead of mutating globals.''')
add("What is variable scope in Python?", r'''Python uses the LEGB rule: Local, Enclosing, Global, Built-in. A name is looked up in that order. Assigning inside a function creates a local unless you declare `global` or `nonlocal`.''')
add("How do I define constants in Python?", r'''By convention, use uppercase names:

```python
MAX_RETRIES = 3
TIMEOUT_SECONDS = 30
```

For type checkers use `Final`: `MAX_RETRIES: Final = 3`.''')
add("What is a namespace in Python?", r'''A namespace is a mapping from names to objects. Modules, functions and classes each have their own namespace, which is why the same variable name can exist in different scopes.''')
add("How do I write a decorator that takes arguments?", r'''```python
import functools

def repeat(times):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for _ in range(times):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def hello():
    print("hi")
```''')
add("Why do I need functools.wraps?", r'''`functools.wraps` copies the original function's name, docstring and metadata onto the wrapper. Without it, debugging and documentation show the wrapper instead of the real function.''')
add("What is the difference between __new__ and __init__?", r'''`__new__` creates and returns the instance; `__init__` initialises an already-created instance. You rarely override `__new__`, mainly for immutable types or singletons.''')
add("What is a metaclass in Python?", r'''A metaclass is the class of a class; it controls how classes are created. Most code never needs one. Prefer `__init_subclass__`, decorators or composition unless you are building a framework.''')
add("What is a descriptor in Python?", r'''A descriptor is an object that defines `__get__`, `__set__` or `__delete__`. It powers `property`, `staticmethod`, `classmethod` and ORM fields. You rarely write one directly.''')
add("How do I add a setter to a property?", r'''```python
class User:
    def __init__(self, name):
        self._name = name

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        if not value:
            raise ValueError("name is required")
        self._name = value
```''')
add("What is an abstract method?", r'''An abstract method must be implemented by subclasses:

```python
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area(self):
        ...

class Square(Shape):
    def __init__(self, side):
        self.side = side
    def area(self):
        return self.side ** 2
```''')

# ---------------------------------------------------------------------- OOP
add("How do I define a class in Python?", r'''```python
class User:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def greet(self):
        return f"Hello, {self.name}"

user = User("Ilhan", 20)
print(user.greet())
```''')
add("What is self in Python?", r'''`self` is the instance passed to methods. It lets a method read and change that instance's attributes. It is a convention, not a keyword, but always use `self`.''')
add("What is __init__ in Python?", r'''`__init__` is the initialiser called after an object is created. It sets up attributes:

```python
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y
```''')
add("How does inheritance work in Python?", r'''```python
class Animal:
    def speak(self):
        return "sound"

class Dog(Animal):
    def speak(self):
        return "woof"
```

`Dog` inherits from `Animal` and can override methods.''')
add("How do I call a parent method in Python?", r'''Use `super()`:

```python
class Dog(Animal):
    def __init__(self, name):
        super().__init__()
        self.name = name
```''')
add("What is method overriding?", r'''A subclass can define a method with the same name as the parent. The subclass version is used for its instances, and `super()` can call the parent version.''')
add("What are dunder methods in Python?", r'''Dunder ("double underscore") methods customise built-in behaviour: `__init__` for construction, `__str__` for printing, `__repr__` for debugging, `__len__` for `len()`, `__eq__` for `==`, `__iter__` for iteration and `__enter__`/`__exit__` for `with`.''')
add("What is the difference between __str__ and __repr__?", r'''`__str__` is the readable form for users; `__repr__` is the unambiguous form for developers. If only one is defined, define `__repr__`:

```python
def __repr__(self):
    return f"User(name={self.name!r})"
```''')
add("How do I compare objects with == in Python?", r'''Implement `__eq__` (and usually `__hash__`):

```python
class Point:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def __eq__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return (self.x, self.y) == (other.x, other.y)
```''')
add("What is a property in Python?", r'''`@property` exposes a method like an attribute, so you can add validation or computed values without changing the interface:

```python
class Circle:
    def __init__(self, radius):
        self.radius = radius

    @property
    def area(self):
        return 3.14159 * self.radius ** 2
```''')
add("What is the difference between staticmethod and classmethod?", r'''A `@staticmethod` has no automatic first argument. A `@classmethod` receives the class as `cls` and is often used as an alternative constructor:

```python
class User:
    def __init__(self, name):
        self.name = name

    @classmethod
    def from_email(cls, email):
        return cls(email.split("@")[0])
```''')
add("What is a dataclass in Python?", r'''`@dataclass` generates `__init__`, `__repr__` and `__eq__`:

```python
from dataclasses import dataclass

@dataclass
class User:
    name: str
    age: int = 0

u = User("Ilhan", 20)
```

Use `frozen=True` for immutable instances.''')
add("What is an abstract base class?", r'''An ABC defines methods that subclasses must implement. See `abc.ABC` and `@abstractmethod`. It is useful for interfaces and plugin systems.''')
add("What is the MRO in Python?", r'''The Method Resolution Order is the order Python searches base classes. Use `ClassName.__mro__` or `ClassName.mro()` to inspect it. `super()` follows the MRO, which matters with multiple inheritance.''')
add("What is composition vs inheritance?", r'''Inheritance models "is a"; composition models "has a". Prefer composition when you only need to reuse behaviour, because it is more flexible and avoids deep hierarchies.''')
add("What is __slots__ in Python?", r'''`__slots__` limits instance attributes and saves memory:

```python
class Point:
    __slots__ = ("x", "y")
    def __init__(self, x, y):
        self.x, self.y = x, y
```

Use it for many small objects.''')
add("What is a namedtuple?", r'''`namedtuple` is a tuple with named fields:

```python
from collections import namedtuple
Point = namedtuple("Point", "x y")
p = Point(1, 2)
print(p.x, p.y)
```

For mutable records prefer a dataclass.''')
add("What is an Enum in Python?", r'''`Enum` defines a set of named constants:

```python
from enum import Enum

class Status(Enum):
    OK = "ok"
    ERROR = "error"

print(Status.OK.value)
```''')
add("How do I make an immutable dataclass?", r'''```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: int
    y: int
```

Frozen dataclasses also get a generated `__hash__`.''')
add("What is a mixin?", r'''A mixin is a small class that adds reusable behaviour through multiple inheritance. It usually has no standalone meaning, for example a `JsonMixin` that adds `to_json()`.''')

# ----------------------------------------------------------------- advanced
add("What is the GIL in Python?", r'''The Global Interpreter Lock lets only one thread execute Python bytecode at a time in CPython. It makes CPython's memory management simpler, but it limits CPU-bound multithreading. Use multiprocessing, native extensions or numpy for CPU parallelism. I/O-bound threads still help because they release the GIL while waiting.''')
add("What is the difference between threading and multiprocessing?", r'''Threads share memory and are good for I/O-bound work, but the GIL limits CPU-bound Python threads. Processes have separate memory and run truly in parallel, but communication is slower and memory usage is higher.''')
add("What is asyncio in Python?", r'''`asyncio` is a library for cooperative concurrency. Async functions run on one thread and pause at `await` points, which is efficient for many network operations.''')
add("How do I run async code in Python?", r'''```python
import asyncio

async def main():
    print("hello")
    await asyncio.sleep(1)
    print("world")

asyncio.run(main())
```''')
add("How do I run async tasks concurrently?", r'''```python
import asyncio

async def fetch(n):
    await asyncio.sleep(1)
    return n

async def main():
    results = await asyncio.gather(fetch(1), fetch(2), fetch(3))
    print(results)

asyncio.run(main())
```''')
add("What do async and await mean?", r'''`async def` defines a coroutine. `await` pauses it until the awaited operation finishes, without blocking the event loop. Only use `await` inside async code.''')
add("When should I use async in Python?", r'''Use async for many concurrent I/O operations: HTTP requests, database calls, websockets and chat servers. Do not use it for CPU-heavy work; use processes or native code for that.''')
add("What is a thread pool in Python?", r'''`concurrent.futures.ThreadPoolExecutor` runs tasks on a pool of threads:

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(fetch, urls))
```''')
add("How do I use multiprocessing in Python?", r'''```python
from multiprocessing import Pool

def square(x):
    return x * x

if __name__ == "__main__":
    with Pool(4) as pool:
        print(pool.map(square, range(10)))
```

Guard process code with `if __name__ == "__main__":`.''')
add("What is a race condition?", r'''A race condition happens when two threads access shared data and the result depends on timing. Protect shared state with `threading.Lock`:

```python
with lock:
    counter += 1
```''')
add("What is a deadlock?", r'''A deadlock happens when threads wait forever for locks held by each other. Prevent it by always acquiring locks in the same order and keeping locked sections short.''')
add("What is a queue in Python?", r'''`queue.Queue` is a thread-safe FIFO queue:

```python
from queue import Queue
q = Queue()
q.put("job")
item = q.get()
q.task_done()
```''')
add("What is a semaphore?", r'''A semaphore limits how many threads can access a resource at once:

```python
import threading
sem = threading.Semaphore(3)
with sem:
    do_work()
```''')
add("What is a coroutine in Python?", r'''A coroutine is an async function that can pause at `await` and resume later. Coroutines are scheduled by an event loop and are the building blocks of asyncio.''')
add("What is a Future in Python?", r'''A Future represents a result that will be available later. `concurrent.futures` and `asyncio` both use futures. You usually get them from executors or `asyncio.gather` instead of creating them manually.''')
add("How does garbage collection work in Python?", r'''CPython uses reference counting to free objects immediately when their count drops to zero. It also has a cyclic garbage collector for reference cycles. You can inspect it with the `gc` module.''')
add("What is reference counting in Python?", r'''Every object tracks how many references point to it. When the count reaches zero, the object is freed. Cycles are handled separately by the cyclic garbage collector.''')
add("Can Python have memory leaks?", r'''Yes. Long-lived containers, caches, global references, closures, circular references with `__del__`, and unclosed resources can keep objects alive. Use tracemalloc, objgraph and careful resource management.''')
add("How do I make Python use less memory?", r'''Use generators and streaming instead of loading everything, prefer arrays or numpy for numbers, use `__slots__` for many small objects, delete unused references, and process files line by line.''')
add("How do I process a large file in Python?", r'''Iterate over it instead of reading it all:

```python
with open("big.txt", encoding="utf-8") as f:
    for line in f:
        process(line)
```''')
add("What is duck typing?", r'''Duck typing means you care about behaviour, not the exact type: if it has the methods you need, it works. Python protocols and `typing.Protocol` express this for type checkers.''')
add("What is monkey patching?", r'''Monkey patching replaces attributes or methods at runtime. It is useful in tests and emergencies but makes code harder to understand. Prefer subclassing or dependency injection in production.''')
add("What is SOLID?", r'''SOLID is five object-oriented design principles: single responsibility, open/closed, Liskov substitution, interface segregation and dependency inversion. In Python, use them as guidelines, not rigid rules.''')
add("What are common design patterns in Python?", r'''Common patterns include factory (choose an implementation), strategy (pass a function or object), observer (callbacks/events), singleton (module-level instance), adapter (wrap an interface) and dependency injection (pass collaborators in).''')
add("What is dependency injection?", r'''Instead of creating dependencies inside a function or class, pass them in:

```python
def send_report(sender, text):
    sender(text)
```

This makes code easier to test and swap.''')
add("What is a good Python project structure?", r'''```text
project/
  pyproject.toml
  README.md
  src/myapp/
    __init__.py
    main.py
    models.py
  tests/
    test_models.py
```

Keep package code in `src/`, tests separate, and configuration in `pyproject.toml`.''')
add("How do I package a Python project?", r'''Use `pyproject.toml` with a build backend such as hatchling or setuptools, then run `python -m build`. This creates a wheel and a source distribution.''')
add("How do I publish a package to PyPI?", r'''Build it with `python -m build`, check it with `twine check dist/*`, then upload with `twine upload dist/*`. You need a PyPI account and an API token.''')
add("What is a Python wheel?", r'''A wheel is a prebuilt binary distribution with the `.whl` extension. It installs faster than a source distribution because it usually does not need to be compiled.''')
add("What is a lock file?", r'''A lock file records exact dependency versions so every machine installs the same environment. Tools such as uv, Poetry and pip-tools generate lock files.''')
add("How do I log in Python?", r'''Use the `logging` module instead of print:

```python
import logging
logging.basicConfig(level=logging.INFO)
logging.info("started")
logging.error("failed: %s", reason)
```''')
add("How do I log to a file in Python?", r'''```python
import logging

logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logging.info("hello")
```''')
add("How do I debug Python code?", r'''Read the traceback from the bottom up. Use `breakpoint()` to open pdb, add logging, and reproduce the bug in a small script or test. VS Code and PyCharm also have visual debuggers.''')
add("How do I write unit tests in Python?", r'''Use `unittest`:

```python
import unittest

class TestMath(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

if __name__ == "__main__":
    unittest.main()
```''')
add("How do I use pytest?", r'''```python
def add(a, b):
    return a + b

def test_add():
    assert add(2, 3) == 5
```

Run `pytest`. Plain asserts and small functions are enough.''')
add("What is a pytest fixture?", r'''A fixture prepares data or resources for tests:

```python
import pytest

@pytest.fixture
def user():
    return {"name": "Ilhan"}

def test_name(user):
    assert user["name"] == "Ilhan"
```''')
add("What is pytest monkeypatch?", r'''`monkeypatch` temporarily replaces attributes, environment variables or functions during a test:

```python
def test_env(monkeypatch):
    monkeypatch.setenv("MODE", "test")
    assert os.getenv("MODE") == "test"
```''')
add("How do I mock in Python?", r'''Use `unittest.mock`:

```python
from unittest.mock import patch

with patch("mymodule.requests.get") as get:
    get.return_value.status_code = 200
    assert fetch() == 200
```''')
add("How do I make Python code faster?", r'''Profile first. Then use built-in functions, sets for membership, `join` for strings, comprehensions, local variables, generators for large data, and libraries such as numpy. Avoid premature optimisation.''')
add("How do I profile Python code?", r'''```bash
python -m cProfile -s cumtime script.py
```

Or use `time.perf_counter`, `timeit`, `py-spy` or `scalene` for deeper analysis.''')

# --------------------------------------------------------------- algorithms
add("Write a Python function to reverse a string.", r'''```python
def reverse(text: str) -> str:
    return text[::-1]
```''')
add("Write a Python function to check if a string is a palindrome.", r'''```python
def is_palindrome(text: str) -> bool:
    cleaned = [c.lower() for c in text if c.isalnum()]
    return cleaned == cleaned[::-1]
```''')
add("Write a Python function to check if a number is prime.", r'''```python
def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True
```''')
add("Write a Python function to compute factorial.", r'''```python
def factorial(n: int) -> int:
    if n < 0:
        raise ValueError("n must be non-negative")
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result
```''')
add("Write a Python function for Fibonacci numbers.", r'''```python
def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```''')
add("Write FizzBuzz in Python.", r'''```python
for n in range(1, 101):
    if n % 15 == 0:
        print("FizzBuzz")
    elif n % 3 == 0:
        print("Fizz")
    elif n % 5 == 0:
        print("Buzz")
    else:
        print(n)
```''')
add("Write a Python function to find the maximum in a list.", r'''```python
def maximum(items):
    if not items:
        raise ValueError("empty list")
    best = items[0]
    for value in items[1:]:
        if value > best:
            best = value
    return best
```''')
add("Write a Python function to sum a list.", r'''```python
def total(numbers):
    return sum(numbers)
```

For a manual version, loop and add each value.''')
add("Write a Python function to count vowels.", r'''```python
def count_vowels(text: str) -> int:
    return sum(1 for c in text.lower() if c in "aeiou")
```''')
add("Write a Python function to remove duplicates while keeping order.", r'''```python
def unique(items):
    return list(dict.fromkeys(items))
```''')
add("Write a Python function to check if two strings are anagrams.", r'''```python
def is_anagram(a: str, b: str) -> bool:
    return sorted(a.replace(" ", "").lower()) == sorted(b.replace(" ", "").lower())
```''')
add("Write a Python binary search function.", r'''```python
def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
```''')
add("Write bubble sort in Python.", r'''```python
def bubble_sort(items):
    a = items[:]
    for i in range(len(a)):
        swapped = False
        for j in range(len(a) - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:
            break
    return a
```''')
add("Write merge sort in Python.", r'''```python
def merge_sort(items):
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    return merged + left[i:] + right[j:]
```''')
add("Write a Python function for the two-sum problem.", r'''```python
def two_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        need = target - value
        if need in seen:
            return [seen[need], i]
        seen[value] = i
    return []
```''')
add("Write a Python function to flatten a nested list.", r'''```python
def flatten(items):
    out = []
    for item in items:
        if isinstance(item, list):
            out.extend(flatten(item))
        else:
            out.append(item)
    return out
```''')
add("Write a Python function to count word frequencies.", r'''```python
from collections import Counter

def word_counts(text: str):
    words = text.lower().split()
    return Counter(words)
```''')
add("Write a Python function to transpose a matrix.", r'''```python
def transpose(matrix):
    return [list(row) for row in zip(*matrix)]
```''')
add("Write a Python function to chunk a list.", r'''```python
def chunk(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]
```''')
add("Write a Python function to compute GCD.", r'''```python
import math

def gcd(a, b):
    return math.gcd(a, b)
```

Manual version: repeatedly replace `a, b` with `b, a % b` until `b == 0`.''')
add("Write a Python function to find the second largest number.", r'''```python
def second_largest(numbers):
    unique = sorted(set(numbers), reverse=True)
    if len(unique) < 2:
        raise ValueError("need at least two distinct values")
    return unique[1]
```''')
add("Write a Python class for a stack.", r'''```python
class Stack:
    def __init__(self):
        self._items = []

    def push(self, value):
        self._items.append(value)

    def pop(self):
        if not self._items:
            raise IndexError("stack is empty")
        return self._items.pop()

    def peek(self):
        return self._items[-1]

    def __len__(self):
        return len(self._items)
```''')
add("Write a Python class for a queue.", r'''```python
from collections import deque

class Queue:
    def __init__(self):
        self._items = deque()

    def enqueue(self, value):
        self._items.append(value)

    def dequeue(self):
        if not self._items:
            raise IndexError("queue is empty")
        return self._items.popleft()

    def __len__(self):
        return len(self._items)
```''')
add("Write a Python class for a bank account.", r'''```python
class BankAccount:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.balance += amount

    def withdraw(self, amount):
        if amount > self.balance:
            raise ValueError("insufficient funds")
        self.balance -= amount
        return amount
```''')
add("Write a Python script to rename files.", r'''```python
from pathlib import Path

folder = Path("photos")
for i, path in enumerate(sorted(folder.glob("*.jpg")), start=1):
    path.rename(folder / f"photo_{i:03d}.jpg")
```''')
add("Write a Python script to read a CSV and compute averages.", r'''```python
import csv

with open("scores.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

values = [float(row["score"]) for row in rows]
print(sum(values) / len(values) if values else 0)
```''')
add("Write a Python script to download a URL.", r'''```python
import requests

response = requests.get("https://example.com", timeout=10)
response.raise_for_status()
with open("page.html", "w", encoding="utf-8") as f:
    f.write(response.text)
```''')
add("Write a Python function with type hints.", r'''```python
def average(values: list[float]) -> float:
    if not values:
        raise ValueError("values must not be empty")
    return sum(values) / len(values)
```''')
add("Write a Python function for run-length encoding.", r'''```python
def rle(text: str) -> str:
    if not text:
        return ""
    out = []
    prev, count = text[0], 1
    for c in text[1:]:
        if c == prev:
            count += 1
        else:
            out.append(f"{prev}{count}")
            prev, count = c, 1
    out.append(f"{prev}{count}")
    return "".join(out)
```''')
add("Write a Python function for a Caesar cipher.", r'''```python
def caesar(text: str, shift: int) -> str:
    out = []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + shift) % 26 + base))
        else:
            out.append(c)
    return "".join(out)
```''')
add("How do I generate a secure password in Python?", r'''```python
import secrets
import string

alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
password = "".join(secrets.choice(alphabet) for _ in range(20))
```''')
add("How do I hash a password in Python?", r'''Never store plain passwords. Use a slow password hash such as Argon2 or bcrypt:

```python
from werkzeug.security import generate_password_hash, check_password_hash

hashed = generate_password_hash(password)
ok = check_password_hash(hashed, attempt)
```''')
add("How do I connect to SQLite in Python?", r'''```python
import sqlite3

with sqlite3.connect("app.db") as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO users (name) VALUES (?)", ("Ilhan",))
    rows = conn.execute("SELECT id, name FROM users").fetchall()
```''')
add("How do I write safe SQL in Python?", r'''Use parameters, never string formatting:

```python
conn.execute("SELECT * FROM users WHERE name = ?", (name,))
```

This prevents SQL injection.''')
add("How do I use pandas?", r'''```python
import pandas as pd

df = pd.read_csv("data.csv")
print(df.head())
print(df["score"].mean())
grouped = df.groupby("team")["score"].mean()
df[df["score"] > 80].to_csv("top.csv", index=False)
```''')
add("How do I use numpy?", r'''```python
import numpy as np

a = np.array([1, 2, 3])
print(a * 2)
print(a.sum(), a.mean())
matrix = np.zeros((2, 3))
```''')
add("How do I plot data in Python?", r'''```python
import matplotlib.pyplot as plt

x = [1, 2, 3]
y = [2, 4, 9]
plt.plot(x, y)
plt.xlabel("x")
plt.ylabel("y")
plt.savefig("plot.png")
```''')
add("What is a Jupyter notebook?", r'''A Jupyter notebook is an interactive document with code cells, outputs, text and plots. It is popular for data analysis and experiments. Install with `pip install notebook` and run `jupyter notebook`.''')
add("What is the difference between venv and conda?", r'''`venv` creates lightweight Python environments with pip. conda is a cross-language package and environment manager that also handles non-Python libraries. For pure Python projects, venv is usually enough.''')
add("How do I freeze dependencies?", r'''`pip freeze > requirements.txt` writes exact installed versions. For applications this is useful; for libraries, keep version ranges in `pyproject.toml` instead.''')
add("What is __init__.py?", r'''`__init__.py` marks a directory as a regular Python package and can run package initialisation code. Modern namespace packages do not require it, but most projects still use it.''')
add("How do relative imports work in Python?", r'''Inside a package use `from .models import User` or `from ..utils import helper`. Relative imports only work inside packages, not in a script run directly.''')
add("How do I fix a circular import?", r'''Move shared code to a third module, import inside the function that needs it, or restructure the package. Circular imports usually signal that modules are too tightly coupled.''')
add("What is sys.path?", r'''`sys.path` is the list of directories Python searches for modules. You can add a path with `sys.path.append(...)`, but prefer installing the package or using a proper project layout.''')
add("How do I check if a file exists in Python?", r'''```python
from pathlib import Path
if Path("data.txt").exists():
    print("found")
```''')
add("How do I create a directory in Python?", r'''```python
from pathlib import Path
Path("output").mkdir(parents=True, exist_ok=True)
```''')
add("How do I delete or copy a file in Python?", r'''```python
from pathlib import Path
import shutil

Path("old.txt").unlink(missing_ok=True)
shutil.copy("a.txt", "b.txt")
shutil.move("a.txt", "archive/a.txt")
```''')
add("How do I read a .env file in Python?", r'''Install python-dotenv:

```python
from dotenv import load_dotenv
import os

load_dotenv()
token = os.getenv("API_TOKEN")
```''')
add("How do I make a simple web API in Python?", r'''FastAPI example:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/hello")
def hello(name: str = "world"):
    return {"message": f"hello {name}"}
```

Run it with `uvicorn main:app --reload`.''')
add("How do I make a simple website with Flask?", r'''```python
from flask import Flask
app = Flask(__name__)

@app.route("/")
def home():
    return "Hello from Flask"

if __name__ == "__main__":
    app.run(debug=True)
```''')
add("How do I make an HTTP request with a timeout?", r'''```python
import requests

try:
    r = requests.get("https://example.com", timeout=5)
    r.raise_for_status()
    print(r.text)
except requests.RequestException as e:
    print("request failed:", e)
```''')
add("How do I retry a failed request in Python?", r'''Use a loop with backoff, or `urllib3.Retry` with requests:

```python
import time
import requests

for attempt in range(3):
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        break
    except requests.RequestException:
        time.sleep(2 ** attempt)
```''')
add("How do I parse HTML in Python?", r'''Use BeautifulSoup:

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(html, "html.parser")
for link in soup.select("a"):
    print(link.get("href"), link.get_text(strip=True))
```''')
add("How do I schedule a task in Python?", r'''For a simple script use the `schedule` library:

```python
import schedule, time

schedule.every().day.at("09:00").do(job)
while True:
    schedule.run_pending()
    time.sleep(30)
```

For production use cron, systemd timers or a job queue.''')
add("How do I send email with Python?", r'''Use `smtplib` with an app password:

```python
import smtplib
from email.message import EmailMessage

msg = EmailMessage()
msg["Subject"] = "Hello"
msg["From"] = "you@example.com"
msg["To"] = "friend@example.com"
msg.set_content("Hi!")

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
    smtp.login("you@example.com", password)
    smtp.send_message(msg)
```''')
add("How do I use a lock in Python?", r'''```python
import threading

lock = threading.Lock()
counter = 0

def increment():
    global counter
    with lock:
        counter += 1
```''')
add("How do I use a process pool in Python?", r'''```python
from concurrent.futures import ProcessPoolExecutor

def square(x):
    return x * x

if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        print(list(pool.map(square, range(10))))
```''')
add("How do I write an async context manager?", r'''```python
class Resource:
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc, tb):
        pass

async def main():
    async with Resource() as r:
        ...
```''')
add("How do I write an async generator?", r'''```python
import asyncio

async def ticks(n):
    for i in range(n):
        await asyncio.sleep(1)
        yield i

async def main():
    async for value in ticks(3):
        print(value)
```''')
add("How do I add a timeout to async code?", r'''```python
import asyncio

try:
    result = await asyncio.wait_for(work(), timeout=5)
except asyncio.TimeoutError:
    print("timed out")
```''')
add("How do I cancel an async task?", r'''Keep the task and call `task.cancel()`, then await it inside `try/except asyncio.CancelledError` if cleanup is needed.''')
add("How do I avoid off-by-one errors in Python?", r'''Remember that `range(start, stop)` excludes `stop`, and list indexes start at 0. For inclusive ranges use `range(start, stop + 1)`. Test boundaries such as empty input, one item and the last index.''')
add("Fix this Python code: print(\"Hello\"", r'''The closing parenthesis is missing:

```python
print("Hello")
```''')
add("Fix this Python code:\nfor i in range(3)\n    print(i)", r'''The `for` line needs a colon:

```python
for i in range(3):
    print(i)
```''')
add("Why does this function share its list between calls? def add(x, items=[]): items.append(x); return items", r'''The default list is created once and reused. Use `None` as the default:

```python
def add(x, items=None):
    if items is None:
        items = []
    items.append(x)
    return items
```''')
add("Fix this code: if name is \"Ilhan\": print(\"hi\")", r'''Use `==` to compare strings, not `is`:

```python
if name == "Ilhan":
    print("hi")
```''')
add("Fix this class: class Dog: def __init__(name): self.name = name", r'''The method is missing `self`:

```python
class Dog:
    def __init__(self, name):
        self.name = name
```''')
add("Why does my lambda print the same value in a loop?", r'''The lambda captures the variable, not its current value. Bind it with a default argument:

```python
funcs = [lambda i=i: i for i in range(3)]
print([f() for f in funcs])  # [0, 1, 2]
```''')
add("Why does my list change when I copy it?", r'''`b = a` copies the reference, not the list. Use `b = a.copy()` for a shallow copy and `copy.deepcopy(a)` for nested data.''')
add("Why is my Python code slow?", r'''Common causes are quadratic loops, repeated string concatenation, unnecessary copies, doing work in Python that numpy could vectorise, and hitting the database or network inside loops. Profile before changing anything.''')
add("How do I compare floating point numbers in Python?", r'''Use `math.isclose`:

```python
import math
math.isclose(0.1 + 0.2, 0.3, rel_tol=1e-9)
```''')
add("How do I calculate percentages in Python?", r'''```python
part, whole = 25, 200
percent = part / whole * 100
print(f"{percent:.1f}%")  # 12.5%
```''')
add("How do I calculate simple interest in Python?", r'''```python
def simple_interest(principal, rate, years):
    return principal * rate * years / 100

print(simple_interest(1000, 5, 2))  # 100.0
```''')
add("How do I convert Celsius to Fahrenheit in Python?", r'''```python
def c_to_f(celsius):
    return celsius * 9 / 5 + 32
```''')
add("How do I check if a number is even or odd in Python?", r'''```python
if n % 2 == 0:
    print("even")
else:
    print("odd")
```''')
add("How do I count the lines in a file?", r'''```python
with open("data.txt", encoding="utf-8") as f:
    count = sum(1 for _ in f)
print(count)
```''')
add("How do I sort a dictionary by value?", r'''```python
data = {"a": 3, "b": 1, "c": 2}
ordered = dict(sorted(data.items(), key=lambda item: item[1]))
```''')
add("How do I invert a dictionary?", r'''```python
original = {"a": 1, "b": 2}
inverted = {value: key for key, value in original.items()}
```

This assumes values are unique.''')
add("How do I group items by a key in Python?", r'''```python
from collections import defaultdict

groups = defaultdict(list)
for name in ["apple", "avocado", "banana"]:
    groups[name[0]].append(name)
```''')
add("How do I sum values with the same key in two dictionaries?", r'''```python
from collections import Counter
total = Counter(a) + Counter(b)
```''')
add("How do I find the most common element in a list?", r'''```python
from collections import Counter
most = Counter(items).most_common(1)[0][0]
```''')
add("How do I split a list into two halves?", r'''```python
mid = len(items) // 2
left, right = items[:mid], items[mid:]
```''')
add("How do I iterate over a list in pairs?", r'''```python
for a, b in zip(items, items[1:]):
    print(a, b)
```''')
add("How do I remove None values from a list?", r'''```python
clean = [x for x in items if x is not None]
```''')
add("How do I check if all items are true?", r'''```python
if all(items):
    ...
if any(items):
    ...
```''')
add("How do I flatten a list of lists in Python?", r'''```python
flat = [x for row in rows for x in row]
```''')
add("How do I find the index of the maximum value?", r'''```python
index = max(range(len(values)), key=values.__getitem__)
```''')
add("How do I read JSON from an API?", r'''```python
import requests
data = requests.get(url, timeout=10).json()
```''')
add("How do I use os.getcwd and change directory?", r'''```python
import os
print(os.getcwd())
os.chdir("/tmp")
```

Prefer `pathlib.Path` for new code.''')
add("How do I run Python code from a string?", r'''Use `exec` or `eval` only for trusted input:

```python
exec("x = 1 + 1")
print(x)
```

Never run untrusted strings.''')
add("How do I use a virtual environment with VS Code?", r'''Select the interpreter with Ctrl+Shift+P → "Python: Select Interpreter" and choose `.venv/bin/python`. The terminal should show `(.venv)` after activation.''')
add("How do I install a local package in editable mode?", r'''```bash
pip install -e .
```

This links the package from your source tree, so changes take effect without reinstalling.''')
add("How do I use logging levels?", r'''`DEBUG`, `INFO`, `WARNING`, `ERROR` and `CRITICAL`. Set the level with `logging.basicConfig(level=logging.INFO)`. Log messages below the level are ignored.''')
add("How do I handle UnicodeDecodeError?", r'''Open the file with the correct encoding, usually UTF-8:

```python
with open("data.txt", encoding="utf-8", errors="replace") as f:
    text = f.read()
```''')
add("How do I test code that uses random numbers?", r'''Seed the generator in the test:

```python
import random
random.seed(42)
```

Or inject a random source / patch `random` so tests are deterministic.''')
add("How do I write a Python script that accepts a file path?", r'''```python
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("usage: script.py FILE")

path = Path(sys.argv[1])
print(path.read_text(encoding="utf-8"))
```''')
add("What is the difference between a shallow copy and a deep copy?", r'''A shallow copy creates a new outer container but shares inner objects. A deep copy recursively copies everything:

```python
import copy
shallow = copy.copy(data)
deep = copy.deepcopy(data)
```''')
add("What is the difference between a list and a generator?", r'''A list stores every item in memory. A generator produces items lazily and can represent huge or infinite sequences. Use generators when you only need to iterate once.''')
add("What is the difference between sort and sorted?", r'''`list.sort()` sorts in place and returns `None`. `sorted()` returns a new list and works on any iterable.''')
add("What is the difference between append and extend?", r'''`append(x)` adds one item; `extend(iterable)` adds every item from an iterable:

```python
a = [1]
a.append([2, 3])  # [1, [2, 3]]
a = [1]
a.extend([2, 3])  # [1, 2, 3]
```''')
add("What is the difference between remove, pop and del?", r'''`remove(value)` deletes by value; `pop(index)` deletes by index and returns it; `del items[index]` deletes by index without returning. `clear()` removes everything.''')
add("What is the difference between a set and a list?", r'''A set stores unique hashable items and gives fast membership tests, but is unordered and cannot hold duplicates. A list keeps order and allows duplicates.''')
add("What is the difference between a tuple and a namedtuple?", r'''A namedtuple is a tuple subclass with named fields, so you can use `p.x` as well as `p[0]`. It is still immutable.''')
add("What is the difference between a module and a script?", r'''A module is imported; a script is executed. The `if __name__ == "__main__":` guard lets the same file work as both.''')
add("What is the difference between deepcopy and copy?", r'''See shallow vs deep copy. `copy.copy` shares nested objects; `copy.deepcopy` copies them recursively.''')
add("What is the difference between bytes and str?", r'''`str` is Unicode text; `bytes` is raw binary data. Encode text to bytes with `.encode("utf-8")` and decode with `.decode("utf-8")`.''')
add("How do I open a file in binary mode?", r'''```python
with open("image.png", "rb") as f:
    data = f.read()
```''')
add("How do I get the size of a file?", r'''```python
from pathlib import Path
size = Path("data.txt").stat().st_size
```''')
add("How do I get the current working directory?", r'''`Path.cwd()` or `os.getcwd()`.''')
add("How do I join paths safely?", r'''Use `pathlib`:

```python
from pathlib import Path
path = Path("data") / "users" / "ilhan.json"
```''')
add("How do I write a CSV file in Python?", r'''```python
import csv

with open("out.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["name", "score"])
    writer.writerow(["Ilhan", 95])
```''')
add("How do I read a file line by line with line numbers?", r'''```python
with open("data.txt", encoding="utf-8") as f:
    for number, line in enumerate(f, start=1):
        print(number, line.rstrip())
```''')
add("How do I remove a file safely?", r'''```python
from pathlib import Path
Path("old.txt").unlink(missing_ok=True)
```''')
add("How do I create a temporary file?", r'''```python
import tempfile
with tempfile.NamedTemporaryFile(mode="w", delete=True) as f:
    f.write("data")
    f.flush()
```''')
add("How do I read stdin in Python?", r'''```python
import sys
for line in sys.stdin:
    print(line.rstrip())
```

Or use `input()` for one line.''')
add("How do I print to stderr?", r'''```python
import sys
print("error", file=sys.stderr)
```''')
add("How do I exit a Python script?", r'''Use `sys.exit(0)` for success or `raise SystemExit("message")` for an error. `sys.exit(1)` signals failure.''')
add("How do I use dataclasses with default values?", r'''```python
from dataclasses import dataclass, field

@dataclass
class Config:
    name: str
    tags: list[str] = field(default_factory=list)
```

Use `default_factory` for mutable defaults.''')
add("How do I validate data in Python?", r'''Use explicit checks for small cases, or pydantic for structured data:

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str = Field(min_length=1)
    age: int = Field(ge=0)
```''')
add("How do I convert a dataclass to a dictionary?", r'''```python
from dataclasses import asdict
data = asdict(user)
```''')
add("How do I copy a dictionary?", r'''`b = a.copy()` for a shallow copy; `copy.deepcopy(a)` for nested data.''')
add("How do I check if a string is a number?", r'''```python
text = "42"
if text.isdigit():
    number = int(text)
```

For decimals use a `try/except ValueError` around `float(text)`.''')
add("How do I convert a number to binary, octal or hex?", r'''```python
print(bin(10))   # 0b1010
print(oct(10))   # 0o12
print(hex(10))   # 0xa
print(format(10, "b"))
```''')
add("How do I pad a number with zeros?", r'''```python
print(f"{7:03d}")   # 007
print(str(7).zfill(3))
```''')
add("How do I generate a range of floats?", r'''`range` only works with integers. Use a list comprehension or numpy:

```python
values = [i / 10 for i in range(11)]
# or
import numpy as np
values = np.arange(0, 1.1, 0.1)
```''')
add("How do I calculate the average of a list?", r'''```python
def average(values):
    return sum(values) / len(values) if values else 0
```''')
add("How do I find the minimum and maximum in a list?", r'''`min(items)` and `max(items)`. Pass `default=` for empty lists, or a `key=` function for custom comparisons.''')
add("How do I count how many times a value appears?", r'''`items.count(value)` for lists, or `Counter(items)[value]` for many queries.''')
add("How do I check if a list is empty?", r'''Use `if not items:` instead of `if len(items) == 0:`.''')
add("How do I concatenate strings efficiently?", r'''Use `"".join(parts)` instead of repeated `+` in a loop, because strings are immutable.''')
add("How do I reverse a dictionary?", r'''```python
inverted = {v: k for k, v in data.items()}
```''')
add("How do I merge dictionaries and sum values?", r'''```python
from collections import Counter
merged = Counter(a) + Counter(b)
```''')
add("How do I check if two lists contain the same elements?", r'''For order-independent comparison: `sorted(a) == sorted(b)` or `Counter(a) == Counter(b)`.''')
add("How do I find missing keys between two dictionaries?", r'''```python
missing = set(a) - set(b)
```''')
add("How do I write a Python function with a docstring and types?", r'''```python
def greet(name: str) -> str:
    """Return a greeting for name."""
    return f"Hello, {name}!"
```''')
add("How do I use a generator to read a large CSV?", r'''```python
import csv

def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yield row

for row in rows("big.csv"):
    process(row)
```''')
add("How do I debug an ImportError?", r'''Check the module name and spelling, make sure the package is installed in the active environment, verify `sys.path`, and avoid naming your file the same as the module you import.''')
add("How do I debug a KeyError?", r'''The key is missing from the dictionary. Use `.get(key, default)`, check with `key in data`, or print `data.keys()` to inspect it.''')
add("How do I debug an IndexError?", r'''You accessed a position outside the sequence. Check `len(items)`, remember indexes start at 0, and guard with `if items:` before using `items[0]`.''')
add("How do I debug a TypeError?", r'''A value has the wrong type or a function got the wrong number of arguments. Read the message, print the types with `type(value)`, and convert explicitly.''')
add("How do I debug a ValueError?", r'''The type is right but the value is invalid, for example `int("abc")`. Validate input and handle it with `try/except ValueError`.''')
add("How do I debug an IndentationError?", r'''Python uses indentation to define blocks. Use 4 spaces consistently and never mix tabs and spaces.''')
add("How do I debug a SyntaxError?", r'''Read the reported line and the line before it. Common causes are missing colons, parentheses or quotes, and using `=` instead of `==` in a condition.''')
add("How do I debug a NameError?", r'''A name is used before it is defined, or it is outside the current scope. Check spelling, imports and variable scope.''')
add("How do I debug a RecursionError?", r'''The recursion has no correct base case or goes too deep. Add a base case or convert it to a loop.''')
add("How do I handle a ZeroDivisionError?", r'''Check the divisor before dividing:

```python
if b == 0:
    raise ValueError("cannot divide by zero")
return a / b
```''')

# ------------------------------------------------------- complete programs
def code_add(q, code, note):
    add(q, "```python\n" + code + "\n```\n\n" + note)


code_add("Write a Python program to calculate a student's grade from marks.", """\
def percentage(marks):
    return sum(marks) / len(marks) if marks else 0.0

def grade_for(pct):
    if pct >= 90: return "A"
    if pct >= 75: return "B"
    if pct >= 60: return "C"
    if pct >= 40: return "D"
    return "F"

marks = [88, 76, 92, 70, 81]
pct = percentage(marks)
print(f"Percentage: {pct:.1f}%")   # 81.4%
print(f"Grade: {grade_for(pct)}")  # B
""", "Validate the range first in real code (`0 <= m <= 100`), and note `sum(marks) / len(marks)` would crash on an empty list. Run it: `python grade.py`.")

code_add("Write a Python function to apply a discount to a price.", """\
def apply_discount(price, percent):
    if price < 0 or not 0 <= percent <= 100:
        raise ValueError("price must be >= 0 and percent in 0..100")
    return round(price * (1 - percent / 100), 2)

print(apply_discount(1000, 15))  # 850.0
print(apply_discount(499, 10))   # 449.1
""", "Good functions validate inputs and fail loudly with `ValueError` instead of returning nonsense. `round(..., 2)` keeps money tidy for display; for billing systems, prefer integer cents.")

code_add("Write Python code to convert between Celsius, Fahrenheit and Kelvin.", """\
def c_to_f(c): return c * 9 / 5 + 32
def f_to_c(f): return (f - 32) * 5 / 9
def c_to_k(c): return c + 273.15
def k_to_c(k): return k - 273.15

print(c_to_f(100))   # 212.0
print(f_to_c(32))    # 0.0
print(c_to_k(0))     # 273.15
print(k_to_c(273.15))  # 0.0
""", "Conversion pairs should round-trip: `f_to_c(c_to_f(25))` gives `25.0`. Small single-purpose functions like these are easy to test.")

code_add("Write a Python program to split a bill including tip.", """\
def split_bill(total, tip_percent, people):
    if people <= 0:
        raise ValueError("people must be positive")
    grand = total * (1 + tip_percent / 100)
    return round(grand / people, 2)

print(split_bill(1200, 10, 4))  # 330.0 per person
""", "Check the edge case `people == 0` before dividing. Return a rounded value for display, but keep the unrounded total if you need it for further maths.")

code_add("Write a Python program to calculate BMI and its category.", """\
def bmi(weight_kg, height_m):
    if weight_kg <= 0 or height_m <= 0:
        raise ValueError("weight and height must be positive")
    return weight_kg / height_m ** 2

def category(value):
    if value < 18.5: return "underweight"
    if value < 25: return "healthy"
    if value < 30: return "overweight"
    return "obese"

value = bmi(70, 1.75)
print(f"BMI: {value:.1f}")          # BMI: 22.9
print(f"Category: {category(value)}")  # healthy
""", "BMI is `kg / m**2`, so height must be in metres, not centimetres. Boundary checks (`< 18.5`, `< 25`) avoid wrong labels at the edges.")

code_add("Write a Python program to check if a year is a leap year.", """\
def is_leap(year):
    return year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)

for y in (2000, 1900, 2024, 2023):
    print(y, is_leap(y))
# 2000 True / 1900 False / 2024 True / 2023 False
""", "The trap is 1900: divisible by 4 and 100 but not 400, so it is not a leap year. 2000 is, because it is divisible by 400.")

code_add("Write Python code to find all prime numbers up to n.", """\
def primes_upto(n):
    if n < 2:
        return []
    sieve = [True] * (n + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            for j in range(i * i, n + 1, i):
                sieve[j] = False
    return [i for i, is_p in enumerate(sieve) if is_p]

print(primes_upto(20))  # [2, 3, 5, 7, 11, 13, 17, 19]
""", "This is the Sieve of Eratosthenes. It only needs checking multiples from `i*i`, because smaller multiples were already crossed out.")

code_add("Write Python code to generate a Fibonacci sequence.", """\
def fibonacci(count):
    fibs = []
    a, b = 0, 1
    for _ in range(count):
        fibs.append(a)
        a, b = b, a + b
    return fibs

print(fibonacci(8))  # [0, 1, 1, 2, 3, 5, 8, 13]
""", "The loop version avoids recursion limits and repeated work. The line `a, b = b, a + b` updates both values together using tuple unpacking.")

code_add("Write Python code to find the GCD and LCM of two numbers.", """\
import math

def lcm(a, b):
    if a == 0 or b == 0:
        return 0
    return abs(a * b) // math.gcd(a, b)

print(math.gcd(48, 36))  # 12
print(lcm(48, 36))       # 144
""", "Use `math.gcd` from the standard library instead of writing Euclid's algorithm by hand. LCM = `|a*b| / gcd(a, b)`; handle zero separately to avoid dividing by zero.")

code_add("Write Python code to analyse a paragraph of text.", """\
from collections import Counter
import re

text = "Python is fun. Python is powerful, and Python is simple to learn."
words = re.findall(r"[a-z]+", text.lower())
counts = Counter(words)

print("words:", len(words))              # 11
print("most common:", counts.most_common(2))  # [('python', 3), ('is', 3)]
print("python count:", counts["python"])  # 3
""", "`re.findall(r\"[a-z]+\", ...)` extracts words and ignores punctuation. Lower-case first so `Python` and `python` count as the same word.")

code_add("Write Python code to test whether a sentence reads the same forwards and backwards.", """\
def is_palindrome(text):
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum())
    return cleaned == cleaned[::-1]

print(is_palindrome("A man, a plan, a canal: Panama"))  # True
print(is_palindrome("hello"))  # False
""", "Normalise first (lowercase, drop spaces/punctuation), then compare with the reversed string using `[::-1]` slicing. Check 'racecar' -> True and 'Noon' -> True.")

code_add("Write Python code to test whether two words are anagrams of each other.", """\
from collections import Counter

def is_anagram(a, b):
    return Counter(a.lower()) == Counter(b.lower())

print(is_anagram("listen", "silent"))  # True
print(is_anagram("hello", "world"))    # False
""", "`Counter` compares character counts, so order does not matter. A faster trick for equal-length strings is `sorted(a) == sorted(b)`, but `Counter` reads clearer.")

code_add("Write Python code for rock, paper, scissors winner logic.", """\
def winner(a, b):
    a, b = a.lower(), b.lower()
    if a == b:
        return "draw"
    beats = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
    return "A wins" if beats[a] == b else "B wins"

print(winner("rock", "scissors"))  # A wins
print(winner("paper", "rock"))     # A wins
print(winner("paper", "paper"))    # draw
""", "A lookup dict beats a long `if/elif` chain here. Validate that inputs are one of the three choices before indexing the dict, or you will get a `KeyError`.")

code_add("Write Python code for a number guessing game logic.", """\
def hint(secret, guess):
    if guess < secret: return "too low"
    if guess > secret: return "too high"
    return "correct"

secret = 42
for guess in (10, 75, 42):
    print(guess, "->", hint(secret, guess))
# 10 -> too low / 75 -> too high / 42 -> correct
""", "Separate the game logic (`hint`) from input/output, and the logic becomes testable without a keyboard. Add `input()` in a loop only for the interactive version.")

code_add("Write a Python function to check password strength.", """\
def strength(pw):
    score = 0
    if len(pw) >= 8: score += 1
    if len(pw) >= 12: score += 1
    if any(c.isupper() for c in pw): score += 1
    if any(c.islower() for c in pw): score += 1
    if any(c.isdigit() for c in pw): score += 1
    if any(not c.isalnum() for c in pw): score += 1
    return score  # 0..6

for pw in ("abc", "password123", "Str0ng!Pass"):
    print(pw, strength(pw))
""", "Length is the biggest factor, so reward it twice. A real system also checks against common-password lists and never stores the raw password (only a salted hash).")

code_add("Write Python code to generate a strong random password.", """\
import secrets
import string

def make_password(length=16):
    if length < 8:
        raise ValueError("length must be at least 8")
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return "".join(secrets.choice(alphabet) for _ in range(length))

pw = make_password()
print("length:", len(pw))  # 16
print("has digit:", any(c.isdigit() for c in pw))
""", "Use `secrets`, not `random`, for passwords: `random` is predictable. This simple version can rarely miss a character class, so production code guarantees at least one digit and symbol.")

code_add("Write a Python function to convert currency with fixed rates.", """\
RATES = {"USD": 1.0, "EUR": 0.92, "INR": 83.5, "AED": 3.67}  # per 1 USD

def convert(amount, from_code, to_code):
    if from_code not in RATES or to_code not in RATES:
        raise ValueError("unknown currency code")
    usd = amount / RATES[from_code]
    return round(usd * RATES[to_code], 2)

print(convert(100, "USD", "EUR"))  # 92.0
print(convert(8350, "INR", "USD"))  # 100.0
""", "Convert everything through one base currency (USD here). Real rates change constantly, so fetch them from an API and cache them, and format money with two decimals.")

code_add("Write Python code to find the number of days between two dates.", """\
from datetime import date

start = date(2026, 1, 1)
end = date(2026, 12, 25)
delta = end - start

print(delta.days)          # 358
print(delta)               # 358 days, 0:00:00
""", "Subtracting two `date` objects gives a `timedelta`; `.days` is the whole-day count. Use `datetime` instead when you also need hours and minutes.")

code_add("Write a Python function to calculate compound interest.", """\
def compound(principal, rate, years):
    if principal < 0 or rate < 0 or years < 0:
        raise ValueError("values must be non-negative")
    return round(principal * (1 + rate) ** years, 2)

print(compound(10000, 0.10, 3))  # 13310.0
""", "Formula: `P * (1 + r) ** t`, where `rate` is a decimal (`0.10` for 10%). `**` is exponentiation. Round only for display, not inside a long calculation chain.")

code_add("Write Python code to show how many days are left until a future date.", """\
from datetime import date

target = date(2030, 1, 1)
today = date.today()
left = (target - today).days
print(f"Days left until {target}: {left}")
""", "Avoid hard-coding 'today' in logic you want to test: pass the date in or compute it in one place. If the target is in the past, `left` is negative, which you can report as 'already passed'.")

# ----------------------------------------------------------- data structures
code_add("Write a Python stack class and use it to check balanced brackets.", """\
class Stack:
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)

    def pop(self):
        if not self.items:
            raise IndexError("pop from empty stack")
        return self.items.pop()

    def is_empty(self):
        return not self.items

def balanced(text):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = Stack()
    for ch in text:
        if ch in "([{":
            stack.push(ch)
        elif ch in pairs:
            if stack.is_empty() or stack.pop() != pairs[ch]:
                return False
    return stack.is_empty()

print(balanced("{(a+b)*[x-y]}"))  # True
print(balanced("(a+b"))           # False
""", "A stack is LIFO: last in, first out. The `pop` on an empty stack must raise, because silently returning `None` hides bugs. Bracket matching is the classic stack problem.")

code_add("Write a Python queue using collections.deque and simulate a ticket line.", """\
from collections import deque

line = deque(["Asha", "Bilal", "Chen"])
line.append("Diya")          # join at the back
print("now serving:", line.popleft())  # Asha
print("waiting:", list(line))          # ['Bilal', 'Chen', 'Diya']
print("front:", line[0])               # Bilal
""", "Queues are FIFO: first in, first out. `deque.popleft()` is O(1), while `list.pop(0)` shifts every element and is O(n). Always import `deque` for queues.")

code_add("Write a Python singly linked list with insert, search and print.", """\
class Node:
    def __init__(self, value, nxt=None):
        self.value = value
        self.next = nxt

class LinkedList:
    def __init__(self):
        self.head = None

    def append(self, value):
        node = Node(value)
        if self.head is None:
            self.head = node
            return
        cur = self.head
        while cur.next is not None:
            cur = cur.next
        cur.next = node

    def contains(self, value):
        cur = self.head
        while cur is not None:
            if cur.value == value:
                return True
            cur = cur.next
        return False

    def to_list(self):
        out, cur = [], self.head
        while cur is not None:
            out.append(cur.value)
            cur = cur.next
        return out

lst = LinkedList()
for x in (10, 20, 30):
    lst.append(x)
print(lst.to_list())       # [10, 20, 30]
print(lst.contains(20))    # True
print(lst.contains(99))    # False
""", "Each node holds a value and a link to the next node. Appending walks to the tail (O(n)); keep a tail pointer if you append often. For most jobs a Python `list` is still simpler and faster.")

code_add("Write a Python binary search tree with insert, search and inorder traversal.", """\
class Node:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None

class BST:
    def __init__(self):
        self.root = None

    def insert(self, value):
        if self.root is None:
            self.root = Node(value)
            return
        cur = self.root
        while True:
            if value < cur.value:
                if cur.left is None:
                    cur.left = Node(value); return
                cur = cur.left
            elif value > cur.value:
                if cur.right is None:
                    cur.right = Node(value); return
                cur = cur.right
            else:
                return  # duplicate: ignore

    def search(self, value):
        cur = self.root
        while cur is not None:
            if value == cur.value: return True
            cur = cur.left if value < cur.value else cur.right
        return False

    def inorder(self):
        out = []
        def walk(node):
            if node is None: return
            walk(node.left); out.append(node.value); walk(node.right)
        walk(self.root)
        return out

tree = BST()
for x in (8, 3, 10, 1, 6):
    tree.insert(x)
print(tree.inorder())   # [1, 3, 6, 8, 10]
print(tree.search(6))   # True
print(tree.search(7))   # False
""", "In a BST, left < node < right, so inorder traversal prints values in sorted order. Worst case is O(n) if the tree degenerates into a line; balanced trees (AVL/red-black) fix that.")

code_add("Write Python code to find the first position of a value with binary search.", """\
def find_first(nums, target):
    lo, hi = 0, len(nums) - 1
    found = -1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            found = mid
            hi = mid - 1   # keep searching left for the first match
        elif nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return found

print(find_first([1, 2, 2, 2, 3], 2))  # 1
print(find_first([1, 2, 3], 9))        # -1
""", "Binary search needs a sorted list. The invariant is: the answer, if it exists, is always inside `nums[lo..hi]`. Return -1 for 'not found' and document that choice.")

code_add("Write Python code to find two numbers that add up to a target (two pointers).", """\
def pair_sum(nums, target):
    left, right = 0, len(nums) - 1
    while left < right:
        total = nums[left] + nums[right]
        if total == target:
            return (nums[left], nums[right])
        if total < target:
            left += 1
        else:
            right -= 1
    return None

print(pair_sum([2, 7, 11, 15], 9))   # (2, 7)
print(pair_sum([1, 2, 3], 99))       # None
""", "Two pointers work only on a sorted list: if the sum is too small, move the left pointer right; too big, move the right pointer left. O(n) time, O(1) extra space.")

code_add("Write Python code to find two numbers that add up to a target (hash map).", """\
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return (seen[need], i)
        seen[x] = i
    return None

print(two_sum([3, 2, 4], 6))  # (1, 2) indices
print(two_sum([3, 3], 6))     # (0, 1) indices
""", "The hash-map version works on unsorted data: for each number, check if its complement was already seen. Trade O(n) space for O(n) time, and it returns indices.")

code_add("Write Python code to find the longest substring without repeating characters.", """\
def longest_unique(text):
    last_seen = {}
    start = 0
    best = ""
    for i, ch in enumerate(text):
        if ch in last_seen and last_seen[ch] >= start:
            start = last_seen[ch] + 1
        last_seen[ch] = i
        if i - start + 1 > len(best):
            best = text[start:i + 1]
    return best

print(longest_unique("abcabcbb"))  # abc
print(longest_unique("pwwkew"))    # wke
""", "This is the sliding-window pattern: keep a window with no duplicates and remember where each character last appeared. Resetting `start` to just after the previous occurrence keeps it O(n).")

code_add("Write Python code to find the top k frequent words.", """\
from collections import Counter

def top_k(text, k):
    counts = Counter(text.lower().split())
    return counts.most_common(k)

print(top_k("a b a c b a", 2))  # [('a', 3), ('b', 2)]
""", "`Counter.most_common(k)` sorts by count for you. For huge inputs use `heapq.nlargest`, but for normal text `Counter` is the right tool.")

code_add("Write Python code to merge two sorted lists.", """\
import heapq

def merge(a, b):
    return list(heapq.merge(a, b))

print(merge([1, 3, 5], [2, 4, 6]))  # [1, 2, 3, 4, 5, 6]
""", "`heapq.merge` merges any number of sorted iterables lazily, one item at a time, so it also works on generators. Hand-writing the two-pointer merge is a common interview task - know both.")

code_add("Write Python code to find the shortest path in an unweighted graph (BFS).", """\
from collections import deque

graph = {
    "A": ["B", "C"],
    "B": ["D"],
    "C": ["D", "E"],
    "D": ["F"],
    "E": ["F"],
    "F": [],
}

def shortest_path(start, goal):
    queue = deque([(start, [start])])
    seen = {start}
    while queue:
        node, path = queue.popleft()
        if node == goal:
            return path
        for nxt in graph.get(node, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, path + [nxt]))
    return None

print(shortest_path("A", "F"))  # ['A', 'B', 'D', 'F']
print(shortest_path("A", "Z"))  # None
""", "BFS explores level by level, so the first time it reaches the goal is via a shortest path (in edges). Mark nodes seen when enqueueing, not when dequeuing, to avoid duplicates.")

code_add("Write Python code to check if a node is reachable in a graph (DFS).", """\
graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}

def reachable(start, goal):
    stack = [start]
    seen = set()
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph.get(node, []))
    return False

print(reachable("A", "D"))  # True
print(reachable("D", "A"))  # False (directed edges)
""", "DFS uses a stack and dives deep first. The `seen` set is essential with cycles, otherwise the search loops forever. Use BFS instead when you need the shortest path.")

code_add("Write Python code to run Dijkstra's shortest path on a weighted graph.", """\
import heapq

graph = {
    "A": [("B", 4), ("C", 1)],
    "B": [("D", 1)],
    "C": [("B", 2), ("D", 5)],
    "D": [],
}

def dijkstra(start):
    dist = {start: 0}
    pq = [(0, start)]
    while pq:
        d, node = heapq.heappop(pq)
        if d > dist.get(node, float("inf")):
            continue
        for nxt, w in graph.get(node, []):
            nd = d + w
            if nd < dist.get(nxt, float("inf")):
                dist[nxt] = nd
                heapq.heappush(pq, (nd, nxt))
    return dist

print(dijkstra("A"))  # {'A': 0, 'C': 1, 'B': 3, 'D': 4}
""", "Dijkstra needs a priority queue (`heapq`, a min-heap) and non-negative weights. The `if d > dist[...]: continue` line skips stale queue entries, a standard optimization.")

code_add("Write Python code to find the second largest unique number in a list.", """\
def second_largest(nums):
    top = second = None
    for x in nums:
        if top is None or x > top:
            second, top = top, x
        elif x != top and (second is None or x > second):
            second = x
    return second

print(second_largest([5, 1, 9, 9, 7]))  # 7
print(second_largest([4, 4]))           # None
""", "Track the top two distinct values in one pass. The `sorted(set(nums))[-2]` shortcut works too, but crashes on lists with fewer than two distinct values unless you guard it.")

code_add("Write Python code to merge overlapping intervals.", """\
def merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [list(ordered[0])]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged

print(merge_intervals([[1, 3], [2, 6], [8, 10]]))  # [[1, 6], [8, 10]]
""", "Sort by start time first. Then extend the current interval if the next one overlaps it, otherwise start a new one. Sorting dominates: O(n log n).")

code_add("Write Python code to rotate a list by k positions.", """\
def rotate(nums, k):
    if not nums:
        return nums
    k %= len(nums)
    return nums[-k:] + nums[:-k] if k else list(nums)

print(rotate([1, 2, 3, 4, 5], 2))  # [4, 5, 1, 2, 3]
print(rotate([1, 2], 5))           # [2, 1]
""", "`k %= len(nums)` handles k larger than the list. Slicing builds a new list (O(n) space); an in-place version uses three reversals. Guard the empty list first.")

code_add("Write Python code to find a duplicate number in a list.", """\
def find_duplicate(nums):
    seen = set()
    for x in nums:
        if x in seen:
            return x
        seen.add(x)
    return None

print(find_duplicate([1, 4, 2, 4, 3]))  # 4
print(find_duplicate([1, 2, 3]))        # None
""", "A `set` gives O(1) membership tests, so this is O(n) time. Returning `None` for 'no duplicate' is a contract you must document and test.")

code_add("Write Python code to flatten a list of lists.", """\
data = [[1, 2], [3], [], [4, 5]]

flat = [x for row in data for x in row]
print(flat)  # [1, 2, 3, 4, 5]
""", "The nested comprehension reads left-to-right: for each row, for each item in that row. For arbitrarily deep nesting you need recursion or an explicit stack.")

code_add("Write Python code to find the first non-repeating character in a string.", """\
from collections import Counter

def first_unique(text):
    counts = Counter(text)
    for ch in text:
        if counts[ch] == 1:
            return ch
    return None

print(first_unique("aabbcdd"))  # c
print(first_unique("aabb"))     # None
""", "Count first, then scan in original order so you return the *first* unique character, not just any one. `Counter` preserves nothing about order of counts, but your loop over `text` does.")

code_add("Write Python code to reverse the order of words in a sentence.", """\
def reverse_words(sentence):
    return " ".join(sentence.split()[::-1])

print(reverse_words("I love Python programming"))
# programming Python love I
""", "`str.split()` with no argument splits on any whitespace and drops empties, so extra spaces are cleaned automatically. `[::-1]` reverses the word list, not the characters.")

# ------------------------------------------------------------ OOP projects
code_add("Write a Python BankAccount class with deposit and withdraw.", """\
class BankAccount:
    def __init__(self, owner, balance=0):
        if balance < 0:
            raise ValueError("balance cannot be negative")
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.balance += amount
        return self.balance

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise ValueError("insufficient funds")
        self.balance -= amount
        return self.balance

    def __repr__(self):
        return f"BankAccount({self.owner!r}, balance={self.balance})"

acc = BankAccount("Ilhan", 500)
acc.deposit(250)
acc.withdraw(100)
print(acc)  # BankAccount('Ilhan', balance=650)
""", "Encapsulate state and validate every mutation: the balance can never go negative through the public methods. `__repr__` makes debugging output readable. Real banking also needs transactions, interest and thread safety.")

code_add("Write a Python gradebook class to track student marks.", """\
class GradeBook:
    def __init__(self):
        self.marks = {}

    def add_mark(self, student, subject, mark):
        if not 0 <= mark <= 100:
            raise ValueError("mark must be 0..100")
        self.marks.setdefault(student, {})[subject] = mark

    def average(self, student):
        subjects = self.marks.get(student, {})
        return sum(subjects.values()) / len(subjects) if subjects else 0.0

    def top_student(self):
        best, best_avg = None, -1
        for name in self.marks:
            avg = self.average(name)
            if avg > best_avg:
                best, best_avg = name, avg
        return best

book = GradeBook()
book.add_mark("Asha", "Maths", 90)
book.add_mark("Asha", "English", 80)
book.add_mark("Bilal", "Maths", 95)
print(book.average("Asha"))   # 85.0
print(book.top_student())     # Bilal
""", "`setdefault` creates the nested dict on first use, avoiding a KeyError dance. Validate marks at the boundary so averages are always trustworthy.")

code_add("Write a Python shopping cart class with a discount method.", """\
class Cart:
    def __init__(self):
        self.items = []  # (name, price, qty)

    def add(self, name, price, qty=1):
        if price < 0 or qty <= 0:
            raise ValueError("price >= 0 and qty > 0 required")
        self.items.append((name, price, qty))

    def total(self):
        return round(sum(p * q for _, p, q in self.items), 2)

    def total_with_discount(self, percent):
        if not 0 <= percent <= 100:
            raise ValueError("percent must be 0..100")
        return round(self.total() * (1 - percent / 100), 2)

cart = Cart()
cart.add("Book", 299, 2)
cart.add("Pen", 20, 5)
print(cart.total())                 # 698.0
print(cart.total_with_discount(10))  # 628.2
""", "Store quantities with items so totals are a single comprehension. A generator expression inside `sum(...)` avoids building an intermediate list.")

code_add("Write a Python to-do list class (in memory).", """\
class TodoList:
    def __init__(self):
        self.tasks = []

    def add(self, title):
        self.tasks.append({"title": title, "done": False})

    def complete(self, index):
        if not 0 <= index < len(self.tasks):
            raise IndexError("no such task")
        self.tasks[index]["done"] = True

    def pending(self):
        return [t["title"] for t in self.tasks if not t["done"]]

todo = TodoList()
todo.add("Learn Python")
todo.add("Build an app")
todo.complete(0)
print(todo.pending())          # ['Build an app']
print(todo.tasks[0]["done"])   # True
""", "This is the testable core of a to-do app. To make it a real program, add a menu loop with `input()` and save tasks to a JSON file (see the JSON lesson).")

code_add("Write a Python library class with borrow and return.", """\
class Library:
    def __init__(self):
        self.books = {}       # title -> copies available
        self.borrowed = set()  # titles currently out

    def add_book(self, title, copies=1):
        self.books[title] = self.books.get(title, 0) + copies

    def borrow(self, title):
        if title not in self.books or self.books[title] == 0:
            return False
        self.books[title] -= 1
        self.borrowed.add(title)
        return True

    def return_book(self, title):
        if title not in self.borrowed:
            return False
        self.borrowed.discard(title)
        self.books[title] += 1
        return True

lib = Library()
lib.add_book("Python Basics", 1)
print(lib.borrow("Python Basics"))       # True
print(lib.borrow("Python Basics"))       # False (none left)
print(lib.return_book("Python Basics"))  # True
""", "A dict counts copies, a set tracks borrowed titles. Returning `False` for impossible operations keeps the demo simple; production code would raise a clear exception instead.")

code_add("Write Python shape classes with area using polymorphism.", """\
class Shape:
    def area(self):
        raise NotImplementedError

class Rectangle(Shape):
    def __init__(self, w, h):
        self.w, self.h = w, h
    def area(self):
        return self.w * self.h

class Circle(Shape):
    def __init__(self, r):
        self.r = r
    def area(self):
        return round(3.14159 * self.r ** 2, 2)

shapes = [Rectangle(4, 5), Circle(3)]
for s in shapes:
    print(type(s).__name__, s.area())
# Rectangle 20 / Circle 28.27
""", "Polymorphism: one loop calls `area()` on different types and each behaves correctly. Add a new shape by writing a new class, without editing existing code (open/closed principle).")

code_add("Write a Python inventory using a dataclass.", """\
from dataclasses import dataclass

@dataclass
class Product:
    name: str
    price: float
    stock: int = 0

    def value(self):
        return round(self.price * self.stock, 2)

products = [Product("Pen", 20, 100), Product("Book", 299, 10)]
print(sum(p.value() for p in products))  # 4990.0
""", "`@dataclass` generates `__init__`, `__repr__` and equality for you. Use it for plain data holders; add behaviour as methods when the object needs real logic.")

code_add("Write Python inheritance example with Person and Employee.", """\
class Person:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def intro(self):
        return f"I am {self.name}, {self.age} years old"

class Employee(Person):
    def __init__(self, name, age, role):
        super().__init__(name, age)
        self.role = role

    def intro(self):
        return super().intro() + f" and I work as a {self.role}"

emp = Employee("Asha", 25, "developer")
print(emp.intro())  # I am Asha, 25 years old and I work as a developer
""", "`super().__init__(...)` reuses the parent constructor instead of copying it. Overriding `intro()` and calling `super().intro()` extends behaviour without duplicating strings.")

code_add("Write a Python expense tracker with totals by category.", """\
class ExpenseTracker:
    def __init__(self):
        self.expenses = []  # (category, amount)

    def add(self, category, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.expenses.append((category, amount))

    def total(self):
        return sum(amount for _, amount in self.expenses)

    def by_category(self):
        totals = {}
        for category, amount in self.expenses:
            totals[category] = totals.get(category, 0) + amount
        return totals

tracker = ExpenseTracker()
tracker.add("food", 250)
tracker.add("travel", 400)
tracker.add("food", 150)
print(tracker.total())        # 800
print(tracker.by_category())  # {'food': 400, 'travel': 400}
""", "This core can be saved to JSON or shown in a web UI unchanged. `totals.get(category, 0)` is the safe way to accumulate into a dict that may not have the key yet.")

code_add("Write a Python contact book with add, search and delete.", """\
class ContactBook:
    def __init__(self):
        self.contacts = {}

    def add(self, name, phone):
        self.contacts[name.lower()] = phone

    def find(self, name):
        return self.contacts.get(name.lower(), "not found")

    def delete(self, name):
        return self.contacts.pop(name.lower(), None) is not None

book = ContactBook()
book.add("Ilhan", "9876500000")
print(book.find("ilhan"))     # 9876500000
print(book.delete("Ilhan"))   # True
print(book.find("Ilhan"))     # not found
""", "Normalise keys (here: lower-case) so lookups are case-insensitive. `dict.pop(key, default)` deletes safely without raising `KeyError`.")

code_add("Write Python code for a quiz scoring function.", """\
QUESTIONS = [
    ("What is the capital of Kerala?", "Thiruvananthapuram"),
    ("What is 7 x 8?", "56"),
    ("Which planet is known as the Red Planet?", "Mars"),
]

def score_quiz(answers):
    score = 0
    for (_, correct), given in zip(QUESTIONS, answers):
        if given.strip().lower() == correct.lower():
            score += 1
    return score

print(score_quiz(["Thiruvananthapuram", "56", "venus"]))  # 2
""", "`zip` pairs questions with answers. Normalising case and whitespace makes grading forgiving. The interactive version only adds `input()` and a print of the result.")

code_add("Write a Python playlist class with next-song playback.", """\
class Playlist:
    def __init__(self):
        self.songs = []
        self.index = 0

    def add(self, title):
        self.songs.append(title)

    def play_next(self):
        if not self.songs:
            return None
        song = self.songs[self.index % len(self.songs)]
        self.index += 1
        return song

pl = Playlist()
for title in ("Song A", "Song B"):
    pl.add(title)
print([pl.play_next() for _ in range(3)])  # ['Song A', 'Song B', 'Song A']
""", "Modulo (`% len(...)`) wraps back to the start, giving repeat playback. Guard the empty playlist before dividing/indexing by its length.")

code_add("Write Python code to split shared expenses fairly.", """\
def split_expenses(total, people):
    if not people:
        return {}
    base = total // len(people)
    extra = total - base * len(people)  # leftover rupees
    return {name: base + (1 if i < extra else 0)
            for i, name in enumerate(people)}

print(split_expenses(1000, ["Asha", "Bilal", "Chen"]))
# {'Asha': 334, 'Bilal': 333, 'Chen': 333}
""", "Integer division leaves a remainder: give one extra rupee to the first `extra` people so the parts always sum exactly to the total. This avoids floating-point money errors.")

code_add("Write Python code to analyse daily temperatures.", """\
temps = [("Mon", 31), ("Tue", 29), ("Wed", 34), ("Thu", 30)]

average = sum(t for _, t in temps) / len(temps)
hottest = max(temps, key=lambda item: item[1])
coldest = min(temps, key=lambda item: item[1])

print(f"average: {average}")     # average: 31.0
print(f"hottest: {hottest}")     # ('Wed', 34)
print(f"coldest: {coldest}")     # ('Tue', 29)
""", "`key=` tells `max`/`min` what to compare (here the temperature, not the day name). A tiny lambda is perfect for one-off keys.")

code_add("Write Python code to scale a recipe for more servings.", """\
def scale_recipe(ingredients, servings, base_servings=4):
    if base_servings <= 0 or servings <= 0:
        raise ValueError("servings must be positive")
    factor = servings / base_servings
    return {name: round(amount * factor, 2)
            for name, amount in ingredients.items()}

recipe = {"flour_g": 500, "sugar_g": 200, "milk_ml": 300}
print(scale_recipe(recipe, 6))  # {'flour_g': 750.0, 'sugar_g': 300.0, 'milk_ml': 450.0}
""", "Everything scales by one factor: `target / base`. Validate servings before dividing, since `base_servings == 0` is a classic crash.")

code_add("Write a Python function to time how long code takes.", """\
import time

def timed(fn, *args):
    start = time.perf_counter()
    result = fn(*args)
    elapsed = time.perf_counter() - start
    return result, round(elapsed, 4)

def total(nums):
    return sum(nums)

result, seconds = timed(total, list(range(100000)))
print(result, "took", seconds, "seconds")
""", "`time.perf_counter()` is the right clock for measuring durations (monotonic, high resolution). Wrapping the call this way measures any function without editing it.")

# ------------------------------------------------------ files, data, debugging
code_add("Write Python code to save and load a text file with pathlib.", """\
from pathlib import Path

path = Path("notes.txt")
path.write_text("first line\\nsecond line\\n", encoding="utf-8")

text = path.read_text(encoding="utf-8")
print(text)
print("lines:", len(text.splitlines()))  # lines: 2
""", "Prefer `pathlib.Path` over `open()` for simple whole-file work: one call writes, one reads. Always pass `encoding=\"utf-8\"` so files behave the same on every system.")

code_add("Write Python code to save and load data as JSON.", """\
import json
from pathlib import Path

tasks = ["Learn Python", "Build an app"]
Path("tasks.json").write_text(json.dumps(tasks, indent=2), encoding="utf-8")

loaded = json.loads(Path("tasks.json").read_text(encoding="utf-8"))
loaded.append("Ship it")
print(loaded)  # ['Learn Python', 'Build an app', 'Ship it']
""", "`json.dumps` turns data into text; `json.loads` turns it back. JSON supports dicts, lists, strings, numbers, booleans and `None` - not arbitrary objects, so lists/dicts are the safe shape.")

code_add("Write Python code to total expenses by category from CSV text.", """\
import csv, io

data = "category,amount\\nfood,250\\ntravel,400\\nfood,150\\n"
totals = {}
for row in csv.DictReader(io.StringIO(data)):
    totals[row["category"]] = totals.get(row["category"], 0) + int(row["amount"])

print(totals)  # {'food': 400, 'travel': 400}
""", "`csv.DictReader` gives one dict per row keyed by the header. Using `io.StringIO` makes the same code testable without a real file. Convert numbers with `int()`/`float()` - CSV values are strings.")

code_add("Write Python code to count log levels in a log text.", """\
from collections import Counter

log = "\\n".join([
    "INFO started",
    "ERROR failed to load",
    "INFO retrying",
    "ERROR timeout",
    "WARN low memory",
])
levels = Counter(line.split()[0] for line in log.splitlines() if line)
print(levels.most_common())  # [('INFO', 2), ('ERROR', 2), ('WARN', 1)]
""", "Split each line and count the first word. Real log parsers also validate the format and guard against empty/malformed lines before indexing `[0]`.")

code_add("Fix this Python bug: a default list argument keeps old items.", """\
# Buggy: def add_tag(tag, tags=[]): tags.append(tag); return tags
# Every call shares the SAME list object created once at definition time.

def add_tag(tag, tags=None):
    if tags is None:   # fresh list per call
        tags = []
    tags.append(tag)
    return tags

print(add_tag("a"))  # ['a']
print(add_tag("b"))  # ['b']  (buggy version gave ['a', 'b'])
""", "Cause: default arguments are evaluated once, so `tags=[]` is one shared list. Fix: default to `None` and create the list inside. This is one of the most tested Python pitfalls.")

code_add("Fix this Python bug: lambdas in a loop all return the last value.", """\
# Buggy: [lambda: i for i in range(3)] -> all return 2 (late binding)

funcs = [(lambda x=i: x) for i in range(3)]
print([f() for f in funcs])  # [0, 1, 2]
""", "Cause: closures capture variables by reference, and `i` is 3-ish (2) by the time they run. Fix: bind the current value as a default argument `x=i`, which is evaluated immediately each iteration.")

code_add("Fix this Python bug: removing items while iterating skips elements.", """\
# Buggy: for x in nums: nums.remove(x)  -> skips items, removed list shifts

nums = [1, 2, 2, 3, 2]
evens_removed = [x for x in nums if x != 2]  # build a new list instead
print(evens_removed)  # [1, 3]
""", "Cause: removing shifts indexes, so the loop jumps over the next item. Fix: iterate over a copy (`nums[:]`) or, cleaner, build a new list with a comprehension as above.")

code_add("Why does 0.1 + 0.2 not equal 0.3 in Python, and how do I handle money?", """\
print(0.1 + 0.2)          # 0.30000000000000004
print(0.1 + 0.2 == 0.3)   # False

# Handle money as integer cents:
price_cents = 1999
total_cents = price_cents * 3
print(total_cents)        # 5997  -> Rs 59.97
""", "Cause: decimals like 0.1 have no exact binary representation. For money, store integer minor units (cents/paise) and format at the end, or use `decimal.Decimal` for exact decimal arithmetic. Never compare floats with `==`. ")

code_add("What is the difference between == and is in Python?", """\
a = [1, 2]
b = [1, 2]
print(a == b)  # True  (equal values)
print(a is b)  # False (different objects)

x = 1000
y = int("1000")
print(x == y)  # True
print(x is y)  # False (usually) - never rely on identity for values
""", "`==` compares values; `is` compares identity ('same object?'). Use `is None` / `is not None` for identity checks against singletons, and `==` for everything else. Small ints/strings may be interned, which makes `is` look like it works - until it doesn't.")

code_add("Fix this Python bug: naming a variable `list` breaks later code.", """\
# Buggy: list = [1, 2, 3]; then list((1, 2)) raises TypeError: 'list' object is not callable

items = [1, 2, 3]
print(list(items))        # [1, 2, 3]
print(sum(items))         # 6
""", "Cause: `list` was rebound from the built-in type to your data. Avoid naming variables after builtins (`list`, `str`, `id`, `type`, `sum` used as a variable). Use plural names like `items`, `names`, `total`.")

code_add("Fix this Python off-by-one bug with range.", """\
# Buggy: for i in range(1, 5) prints 1..4, missing 5

for i in range(1, 6):   # stop value is exclusive, so use 6
    print(i, end=" ")
print()  # 1 2 3 4 5
""", "`range(start, stop)` includes `start` but excludes `stop`. Most off-by-one bugs are a wrong `stop`, or using `len(items)` where the last valid index is `len(items) - 1`. Test the boundaries every time.")

code_add("Write a Python function that safely parses an integer from text.", """\
def parse_int(text, default=None):
    try:
        return int(text.strip())
    except (ValueError, AttributeError):
        return default

print(parse_int("42"))     # 42
print(parse_int(" 7 "))    # 7
print(parse_int("abc"))    # None
print(parse_int("3.5", 0))  # 0
""", "`int()` raises `ValueError` for non-numbers and `AttributeError` if `text` is not a string. Catching and returning a documented default is safer than crashing on user input. Note `\"3.5\"` is *not* a valid int.")

code_add("Write a Python timer decorator.", """\
import time
from functools import wraps

def timed(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        print(f"{fn.__name__} took {time.perf_counter() - start:.4f}s")
        return result
    return wrapper

@timed
def add_up(n):
    return sum(range(n))

print(add_up(100000))  # 4999950000, plus a timing line
""", "A decorator wraps a function to add behaviour (timing, logging, retry) without editing it. Always use `@functools.wraps` so the wrapper keeps the original name and docstring.")

code_add("Write a Python retry decorator that retries a failing function.", """\
from functools import wraps

def retry(times=3):
    def store(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            last_error = None
            for _ in range(times):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    last_error = e
            raise last_error
        return wrapper
    return store

attempts = []
@retry(times=3)
def flaky():
    attempts.append(1)
    if len(attempts) < 3:
        raise ValueError("not yet")
    return "ok"

print(flaky(), "attempts:", len(attempts))  # ok attempts: 3
""", "Retry only *transient* failures (network glitches), with a small delay in real code - never retry permanent errors like wrong passwords. Re-raise the last error so failures are not hidden.")

code_add("Write a Python generator that yields even numbers.", """\
def evens_upto(n):
    for x in range(n + 1):
        if x % 2 == 0:
            yield x

evens = evens_upto(6)
print(next(evens))  # 0
print(list(evens))  # [2, 4, 6]
""", "A function with `yield` is a generator: calling it creates an iterator that produces values on demand instead of building a whole list. Generators save memory on large or infinite sequences.")

code_add("Write Python code to group students by grade using itertools.groupby.", """\
from itertools import groupby

students = [
    ("Asha", "A"), ("Bilal", "B"), ("Chen", "A"), ("Diya", "C"),
]
ordered = sorted(students, key=lambda s: s[1])  # groupby needs sorted input
groups = {grade: [name for name, _ in group]
          for grade, group in groupby(ordered, key=lambda s: s[1])}

print(groups)  # {'A': ['Asha', 'Chen'], 'B': ['Bilal'], 'C': ['Diya']}
""", "`itertools.groupby` only groups *consecutive* equal keys, so sort first - forgetting this is the classic `groupby` bug. For simple cases a plain dict loop is clearer.")

code_add("Write Python code with an Enum for traffic lights.", """\
from enum import Enum

class Light(Enum):
    RED = "stop"
    YELLOW = "wait"
    GREEN = "go"

    def next(self):
        order = [Light.RED, Light.YELLOW, Light.GREEN]
        return order[(order.index(self) + 1) % len(order)]

light = Light.RED
for _ in range(3):
    print(light.name, "->", light.value)
    light = light.next()
""", "`Enum` replaces magic strings/numbers with named, comparable values and catches typos. Store the behaviour (`next`) on the enum when the cycle is fixed.")

code_add("Write a Python dataclass that validates its fields.", """\
from dataclasses import dataclass

@dataclass
class Product:
    name: str
    price: float

    def __post_init__(self):
        if self.price < 0:
            raise ValueError("price cannot be negative")
        if not self.name.strip():
            raise ValueError("name cannot be empty")

try:
    Product("Pen", -5)
except ValueError as e:
    print("rejected:", e)  # rejected: price cannot be negative

print(Product("Pen", 20))  # Product(name='Pen', price=20)
""", "`__post_init__` runs right after the generated `__init__`, so invariants ('price >= 0') are enforced from birth. Invalid objects can never exist - that is the point of validation in constructors.")

code_add("How do I test a discount function with assert in Python?", """\
def apply_discount(price, percent):
    if price < 0 or not 0 <= percent <= 100:
        raise ValueError("invalid input")
    return round(price * (1 - percent / 100), 2)

assert apply_discount(100, 0) == 100.0      # no discount
assert apply_discount(100, 100) == 0.0      # free
assert apply_discount(200, 25) == 150.0     # normal case
try:
    apply_discount(-5, 10)
    raise AssertionError("should have raised")
except ValueError:
    pass  # invalid input correctly rejected

print("all tests passed")
""", "Test the normal case *and* the edges: 0%, 100%, and invalid input. `assert` statements are the quickest tests; pytest/unittest organise the same checks into suites with better reports.")

code_add("How do I write a unittest test case in Python?", """\
import unittest

def total_price(items):
    return sum(items)

class TestTotalPrice(unittest.TestCase):
    def test_empty_cart(self):
        self.assertEqual(total_price([]), 0)

    def test_normal_cart(self):
        self.assertEqual(total_price([100, 200, 300]), 600)

if __name__ == "__main__":
    unittest.main()
""", "Run it with `python test_cart.py`: it prints `OK` when both tests pass. Test method names must start with `test_`. Use `assertAlmostEqual` for floats, never `assertEqual` on computed decimals.")

# ------------------------------------------------- expert coding workflow
add("How do you approach a coding problem step by step?", r'''Use the same method every time:

1. **Restate** the problem in one sentence, with inputs and outputs.
2. **Examples**: write 2-3 concrete cases by hand, including the expected output.
3. **Edge cases**: empty input, one element, duplicates, negatives, huge input.
4. **Brute force first**: a correct simple solution beats a clever broken one.
5. **Optimise only if needed**: then state the time/space complexity honestly.
6. **Test**: run your examples plus edge cases before declaring it done.

Example - "add up all even numbers in a list": inputs are a list, output is a number. Edge cases: `[]` -> 0, `[1, 3]` -> 0, `[-2, 4]` -> 2.

```python
def sum_evens(nums):
    return sum(x for x in nums if x % 2 == 0)

print(sum_evens([]))        # 0
print(sum_evens([1, 3]))    # 0
print(sum_evens([-2, 4]))   # 2
```

Complexity: O(n) time, O(1) extra space. This plan-first habit is what separates reliable code from code that only works on the demo.''')

add("What edge cases should I test in any program?", r'''Before calling code done, test:

- **Empty**: `[]`, `""`, `0`, `None` where allowed
- **Single**: one element, one character, one item
- **Boundaries**: 0, -1, 1, max allowed, just past max
- **Duplicates**: repeated values, already-sorted/reverse-sorted data
- **Invalid input**: wrong type, negative where positive is required, missing keys
- **Division**: divisor = 0
- **Large input**: does it finish quickly enough (complexity)?

```python
def average(nums):
    if not nums:
        return 0.0  # documented choice, not a crash
    return sum(nums) / len(nums)

print(average([]))       # 0.0
print(average([5]))      # 5.0
print(average([1, 2]))   # 1.5
```

Most real-world bugs live in these cases, not in the happy path. Writing the test cases *first* is the cheapest debugging tool there is.''')

add("Explain the time complexity of common operations.", r'''Big-O describes how work grows with input size `n`:

- List lookup by index `items[0]`: O(1). List lookup by value `x in items`: O(n) - it scans.
- Set/dict lookup `x in s`: O(1) average - that is why sets exist.
- Sorting: O(n log n).
- Nested loop over all pairs: O(n^2) - fine for n=100 (10k ops), painful at n=100,000 (10^10).

```python
# O(n^2): 5000 items -> 25 million comparisons. Avoid.
def has_duplicate_slow(items):
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j]:
                return True
    return False

# O(n): one pass with a set.
def has_duplicate_fast(items):
    return len(items) != len(set(items))

print(has_duplicate_fast([1, 2, 3, 2]))  # True
```

Rule: pick the data structure whose operations match your access pattern, and complexity usually fixes itself.''')

add("How do I debug a program systematically?", r'''Do not guess randomly. Follow this loop:

1. **Reproduce** it with the smallest failing input. If you cannot reproduce it, you do not understand it yet.
2. **Read the traceback**: the last line names the error; the stack shows exactly which line raised it.
3. **Form one hypothesis**: "this value is `None` here" - then check it with a print of `type(value)` and `value`.
4. **Fix one thing**, re-run the reproduction.
5. **Regression-test**: re-run your earlier passing examples so the fix did not break something else.

```python
def get_name(user):
    return user["name"].strip()

users = [{"name": " Asha "}, {"age": 30}]  # second dict has no "name"
for u in users:
    try:
        print(get_name(u))
    except KeyError:
        print("missing name in:", u)  # handled instead of crashing
```

Printing types/values at the failure point usually reveals the bug in under a minute. Random changes waste hours.''')

add("What makes code clean and professional?", r'''Clean code is code the next reader (often you) can reason about:

- **Names say intent**: `total_price` not `tp`; `users_over_18` not `u18`.
- **One job per function**, short enough to read at a glance.
- **Guard clauses**: handle invalid/empty cases first, then the main path - no deep `else` pyramids.
- **No magic numbers**: name them (`MAX_ITEMS = 100`).
- **Validate at boundaries**, trust inside: check types/ranges where data enters.
- **Comments explain *why***, never restate *what* the code obviously does.

```python
# Messy
def f(a,b):
    if a!=0:
        if b>10:
            return a*b*2
    return 0

# Clean
def double_if_large(a, b, limit=10):
    """Return 2*a*b when a is non-zero and b exceeds limit, else 0."""
    if a == 0 or b <= limit:
        return 0
    return a * b * 2
```

Small functions + honest names + edge-case handling will make beginner code look professional immediately.''')

code_add("Explain this Python code: a loop that builds a total.", """\
total = 0
for x in [3, 7, 2, 8]:
    if x % 2 == 0:
        total += x
print(total)  # 10
""", "Line by line: `total` starts at 0. The loop visits 3, 7, 2, 8. `x % 2 == 0` is true only for even numbers (2 and 8), so `total` becomes 2, then 10. The `print` shows 10. The one-line version is `sum(x for x in [3, 7, 2, 8] if x % 2 == 0)` - same result, clearer intent for many readers.")

code_add("Refactor this messy Python code to be cleaner.", """\
# Before: def calc(l): ... with cryptic names, flag variable, deep nesting.

def sum_of_evens(numbers):
    \"\"\"Return the sum of the even numbers in numbers.\"\"\"
    total = 0
    for n in numbers:
        if n % 2 == 0:
            total += n
    return total

print(sum_of_evens([1, 2, 3, 4]))  # 6
""", "Changes made: meaningful names (`numbers`, `total`), a docstring stating the contract, and no flag variable. Behaviour is identical - refactoring must never change results, only readability. Always re-run your examples after refactoring.")

# ---------------------------------------------- powerful coding: hard algorithms
code_add("Write Python quicksort and mergesort from scratch.", """\
def quicksort(nums):
    if len(nums) <= 1:
        return list(nums)
    pivot = nums[len(nums) // 2]
    left = [x for x in nums if x < pivot]
    mid = [x for x in nums if x == pivot]
    right = [x for x in nums if x > pivot]
    return quicksort(left) + mid + quicksort(right)

def mergesort(nums):
    if len(nums) <= 1:
        return list(nums)
    half = len(nums) // 2
    left, right = mergesort(nums[:half]), mergesort(nums[half:])
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    return merged + left[i:] + right[j:]

data = [5, 2, 9, 1, 7, 2]
print(quicksort(data))   # [1, 2, 2, 5, 7, 9]
print(mergesort(data))   # [1, 2, 2, 5, 7, 9]
""", "In practice use built-in `sorted()` (Timsort, O(n log n) worst case). Quicksort averages O(n log n) but degrades to O(n^2) with bad pivots; mergesort guarantees O(n log n) using O(n) extra space. Interviewers want the partition/merge idea, not hand-rolled production sorts.")

code_add("Write a Python LRU cache implementation.", """\
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.cache = OrderedDict()

    def get(self, key):
        if key not in self.cache:
            return -1
        self.cache.move_to_end(key)  # mark most recently used
        return self.cache[key]

    def put(self, key, value):
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)  # evict least recently used

c = LRUCache(2)
c.put("a", 1); c.put("b", 2)
print(c.get("a"))  # 1  (a is now most recent)
c.put("c", 3)      # evicts b
print(c.get("b"))  # -1
print(c.get("c"))  # 3
""", "`OrderedDict.move_to_end` + `popitem(last=False)` gives O(1) get/put. This exact design (dict + recency order) is what real LRU caches use; `functools.lru_cache` is the stdlib shortcut for functions.")

code_add("Write a Python trie for prefix search.", """\
class Trie:
    def __init__(self):
        self.children = {}
        self.end = False

    def insert(self, word):
        node = self
        for ch in word:
            node = node.children.setdefault(ch, Trie())
        node.end = True

    def search(self, word):
        node = self._find(word)
        return node is not None and node.end

    def has_prefix(self, prefix):
        return self._find(prefix) is not None

    def _find(self, text):
        node = self
        for ch in text:
            if ch not in node.children:
                return None
            node = node.children[ch]
        return node

t = Trie()
for w in ("cat", "car", "dog"):
    t.insert(w)
print(t.search("car"))      # True
print(t.search("ca"))       # False (not a full word)
print(t.has_prefix("ca"))   # True
""", "A trie shares prefixes: 'cat' and 'car' share the 'ca' path. Lookup is O(len(word)) regardless of dictionary size - why search engines and autocomplete use tries.")

code_add("Solve climbing stairs with dynamic programming in Python.", """\
def climb_stairs(n):
    # ways(n) = ways(n-1) + ways(n-2); keep only the last two values
    if n <= 0:
        return 0
    a, b = 1, 1  # ways(0), ways(1)
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b

for n in (1, 2, 3, 5, 10):
    print(n, climb_stairs(n))
# 1 1 / 2 2 / 3 3 / 5 8 / 10 89
""", "DP recipe: define the state, write the recurrence, handle base cases, then iterate instead of recursing. The naive recursion repeats subproblems exponentially; this loop is O(n) time, O(1) space.")

code_add("Write Python code to find the fewest coins for an amount (DP).", """\
def min_coins(amount, coins):
    INF = amount + 1
    best = [0] + [INF] * amount  # best[x] = fewest coins for x
    for x in range(1, amount + 1):
        for c in coins:
            if c <= x:
                best[x] = min(best[x], best[x - c] + 1)
    return -1 if best[amount] == INF else best[amount]

print(min_coins(11, [1, 2, 5]))  # 3  (5+5+1)
print(min_coins(3, [2]))         # -1 (impossible)
""", "Build answers for every amount from 0 upward: each amount is 1 coin plus the best smaller amount. Greedy (largest first) fails on some coin systems, e.g. amount 6 with [1, 3, 4] - DP is guaranteed optimal.")

code_add("Write Python code to generate all subsets with backtracking.", """\
def subsets(nums):
    out = []
    def bt(start, current):
        out.append(list(current))
        for i in range(start, len(nums)):
            current.append(nums[i])
            bt(i + 1, current)
            current.pop()  # backtrack
    bt(0, [])
    return out

print(subsets([1, 2, 3]))
# [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]
""", "Backtracking = choose, recurse, undo. Appending before the loop records the current subset at every depth, giving all 2^n subsets. Time is O(n * 2^n) because of copying lists.")

code_add("Write a Python union-find (disjoint set) with path compression.", """\
class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # path halving
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True

uf = UnionFind(5)
print(uf.union(0, 1), uf.union(1, 2))   # True True
print(uf.find(2) == uf.find(0))         # True
print(uf.union(0, 2))                   # False (already connected)
""", "Union-Find tracks connected components (networks, grids, Kruskal's MST algorithm). Union by rank keeps trees shallow; path compression makes finds almost O(1) amortised.")

code_add("Write Python code to evaluate an expression in postfix (RPN) notation.", """\
def eval_rpn(tokens):
    stack = []
    ops = {
        "+": lambda a, b: a + b,
        "-": lambda a, b: a - b,
        "*": lambda a, b: a * b,
        "/": lambda a, b: int(a / b),  # truncate toward zero
    }
    for tok in tokens:
        if tok in ops:
            b, a = stack.pop(), stack.pop()  # right operand first!
            stack.append(ops[tok](a, b))
        else:
            stack.append(int(tok))
    return stack[0]

print(eval_rpn(["2", "1", "+", "3", "*"]))  # 9
print(eval_rpn(["4", "13", "5", "/", "+"]))  # 6
""", "Postfix needs no parentheses: numbers push, operators pop two values. Pop order matters: the first pop is the *right* operand. Using a dict of functions replaces long if/elif chains (dispatch pattern).")

code_add("Write Python code to rotate a 2D matrix 90 degrees clockwise.", """\
def rotate(matrix):
    # transpose, then reverse each row
    return [list(reversed(row)) for row in zip(*matrix)]

m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
for row in rotate(m):
    print(row)
# [7, 4, 1] / [8, 5, 2] / [9, 6, 3]
""", "`zip(*matrix)` transposes rows/columns in one line. For square matrices you can also do it in place (transpose + reverse). Non-square input works too with this version.")

code_add("Write Python code for run-length encoding and decoding a string.", """\
def encode(text):
    if not text:
        return ""
    parts, count, prev = [], 1, text[0]
    for ch in text[1:] + " ":
        if ch == prev:
            count += 1
        else:
            parts.append(f"{prev}{count}")
            prev, count = ch, 1
    return "".join(parts)

def decode(text):
    out, i = [], 0
    while i < len(text):
        ch, num = text[i], ""
        i += 1
        while i < len(text) and text[i].isdigit():
            num += text[i]; i += 1
        out.append(ch * int(num))
    return "".join(out)

encoded = encode("aaabbc")
print(encoded)          # a3b2c1
print(decode(encoded))  # aaabbc
""", "RLE compresses runs of repeats - great for simple data, useless when nothing repeats. The sentinel space at the end flushes the last run without a special case after the loop.")

code_add("Write Python code to sort students by grade then name.", """\
students = [
    ("Chen", "B", 80), ("Asha", "A", 95),
    ("Bilal", "A", 88), ("Diya", "B", 91),
]

# grade A before B, then higher marks first, then name
by_grade_marks = sorted(students, key=lambda s: (s[1], -s[2], s[0]))
print(by_grade_marks)
# [('Asha', 'A', 95), ('Bilal', 'A', 88), ('Diya', 'B', 91), ('Chen', 'B', 80)]
""", "A tuple key sorts lexicographically: first by grade, ties broken by `-marks` (negation reverses numeric order), then name. This one pattern replaces multi-pass sorting hacks.")

code_add("Write Python code to extract emails and phone numbers with regex.", """\
import re

text = "Contact asha@example.com or call 98765-43210. Support: help@ilyan.app"
emails = re.findall(r"[\\w.+-]+@[\\w-]+\\.[\\w.]+", text)
phones = re.findall(r"\\b\\d{5}-\\d{5}\\b", text)

print(emails)  # ['asha@example.com', 'help@ilyan.app']
print(phones)  # ['98765-43210']
""", "Patterns: `[\\w.+-]+` = word chars, dots, plus, hyphen (local part); `\\d{5}` is five digits. Regex is for extraction/validation at boundaries - keep patterns simple and test them on real strings.")

code_add("Write Python code to run tasks in threads and collect results.", """\
from concurrent.futures import ThreadPoolExecutor

def square(x):
    return x * x

with ThreadPoolExecutor(max_workers=4) as ex:
    results = list(ex.map(square, range(1, 6)))

print(results)  # [1, 4, 9, 16, 25]
""", "`ThreadPoolExecutor.map` preserves input order. Threads suit I/O-bound work (network, files); CPU-bound pure Python is slowed by the GIL, so use processes (`ProcessPoolExecutor`) for heavy calculations.")

code_add("Write Python async code that runs two waits concurrently.", """\
import asyncio

async def greet(name, delay):
    await asyncio.sleep(delay)
    return f"Hello {name}"

async def main():
    results = await asyncio.gather(
        greet("slow", 0.05),
        greet("fast", 0.01),
    )
    print(results)  # ['Hello slow', 'Hello fast']

asyncio.run(main())
""", "`await` pauses this coroutine without blocking the thread, letting others run. `gather` runs both together (~0.05s total, not 0.06s sequential) and returns results in argument order. Async shines for I/O-bound code.")

code_add("Write a custom Python iterator class (countdown).", """\
class Countdown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current < 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value

print(list(Countdown(3)))  # [3, 2, 1, 0]
""", "The iterator protocol: `__iter__` returns the iterator, `__next__` yields values and raises `StopIteration` when done. A generator with `yield` (previous lesson) is the easier way to write the same thing.")

code_add("Write a Python Temperature class using a property with validation.", """\
class Temperature:
    def __init__(self, celsius):
        self.celsius = celsius  # goes through the setter

    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        if value < -273.15:
            raise ValueError("below absolute zero")
        self._celsius = value

    @property
    def fahrenheit(self):
        return self.celsius * 9 / 5 + 32

t = Temperature(100)
print(t.fahrenheit)  # 212.0
t.celsius = 0
print(t.fahrenheit)  # 32.0
try:
    t.celsius = -300
except ValueError as e:
    print("rejected:", e)  # rejected: below absolute zero
""", "`@property` lets validation run on every assignment while keeping normal attribute syntax. This is the standard Python way to guard invariants without Java-style getters/setters everywhere.")

code_add("Write Python code for a generator pipeline (filter, square, take).", """\
from itertools import islice

def pipeline(numbers):
    evens = (x for x in numbers if x % 2 == 0)
    squares = (x * x for x in evens)
    return squares

result = list(islice(pipeline(range(20)), 3))
print(result)  # [0, 4, 16]
""", "Each generator stage pulls from the previous one only when asked, so `islice(..., 3)` stops after 3 squares - no wasted work on the other 17 numbers. Pipelines like this are Python's Unix pipes.")

code_add("Write a Python memoization example with functools.lru_cache.", """\
from functools import lru_cache

@lru_cache(maxsize=None)
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

print(fibonacci(50))  # 12586269025 (instant, not exponential)
print(fibonacci.cache_info().hits, "cache hits")
""", "Without caching, naive recursion repeats fib(48) astronomically many times. `lru_cache` memoises arguments automatically: O(n) time. Use the loop/DP version when mutation or stack depth matters.")

code_add("How do you solve a dynamic programming problem from scratch?", """\
# Step 1: define F(n) = fewest days to read n pages, reading 1 or 2/day.
# Step 2: F(0)=0, F(1)=1.  Step 3: F(n) = 1 + min(F(n-1), F(n-2)).
# Step 4: fill a table bottom-up, so every sub-answer exists when needed.

def min_days(n):
    if n == 0:
        return 0
    table = [0] * (n + 1)
    table[1] = 1
    for pages in range(2, n + 1):
        table[pages] = 1 + min(table[pages - 1], table[pages - 2])
    return table[n]

print(min_days(10))  # 5
""", "Always start with the definition 'F(x) means ...', the base cases, then the recurrence in words before code. If you cannot state those three, do not start typing - that discipline is the whole DP skill.")

add("How do you review code like a professional?", r'''Review in this order:

1. **Correctness**: edge cases (empty, zero, huge), error handling, off-by-ones.
2. **Clarity**: names, one job per function, no dead code or commented-out blocks.
3. **Safety**: unvalidated input, secrets in code, SQL string-building, unsafe `eval`.
4. **Performance**: accidental O(n^2), repeated work inside loops, wrong data structure.
5. **Style**: formatting/linting - let tools (`ruff`, `black`) own this, not comments.

```python
# Weak code to review:
def total_a(p):
    t = 0
    for x in p:
        t = t + x["price"]
    return t
```

Review notes: rename to `total_amount(products)`; it crashes with `KeyError` if a product lacks `"price"` - validate or use `.get()` with a documented default; `t = t + ...` is fine but `t += ...` reads better. Good reviews explain the *why* and suggest the fix, never just complain.''')

add("Review this code and find the bugs: def avg(nums): return sum(nums)/len(nums)", r'''Bugs and risks:

1. **Crash on empty list**: `avg([])` raises `ZeroDivisionError`. Decide and document the contract: return `0.0`, or raise a clear `ValueError`.
2. **No type safety**: `avg(["a"])` raises `TypeError` deep inside `sum` - acceptable, but a friendlier check improves the message.
3. **None input**: `avg(None)` raises `TypeError` - guard if `None` is possible.

```python
def average(nums):
    """Return the mean of nums, or 0.0 for an empty sequence."""
    values = list(nums)
    if not values:
        return 0.0
    return sum(values) / len(values)
```

`list(nums)` also accepts generators safely (a generator has no `len`). The one-line original works only on the happy path - that is exactly what review exists to catch.''')

code_add("Write a complete Python CLI argument parser for a mini project.", """\
import argparse

def build_parser():
    p = argparse.ArgumentParser(description="Expense tracker")
    p.add_argument("--budget", type=float, default=1000.0, help="monthly budget")
    p.add_argument("--category", choices=["food", "travel", "other"], default="food")
    p.add_argument("--verbose", action="store_true")
    return p

args = build_parser().parse_args(["--budget", "500", "--category", "travel", "--verbose"])
print(args.budget, args.category, args.verbose)  # 500.0 travel True
""", "`argparse` gives typed flags, choices, help text and error messages for free. `type=float` converts and validates; `choices=` rejects bad values. This is the standard front-end for serious CLI tools.")

code_add("Write Python code to build a small report file for student marks.", """\
from pathlib import Path

students = {"Asha": [90, 80, 85], "Bilal": [95, 88, 91]}

lines = ["Marks Report", "=" * 20]
for name, marks in sorted(students.items()):
    avg = sum(marks) / len(marks)
    lines.append(f"{name}: average {avg:.1f}")
lines.append("=" * 20)
lines.append(f"class average: {sum(sum(m) for m in students.values()) / sum(len(m) for m in students.values()):.1f}")

report = "\\n".join(lines)
Path("report.txt").write_text(report, encoding="utf-8")
print(report)
""", "Build text with a list of lines + `join` (fast, clean), sort for deterministic output, and format numbers at the end (`:.1f`). Writing via `pathlib` keeps encoding explicit.")

code_add("Write Python todo persistence: save and load tasks from JSON safely.", """\
import json
from pathlib import Path

FILE = Path("todo.json")

def load_tasks():
    if not FILE.exists():
        return []
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []  # corrupted file: start fresh instead of crashing
    return data if isinstance(data, list) else []

def save_tasks(tasks):
    FILE.write_text(json.dumps(tasks, indent=2), encoding="utf-8")

tasks = load_tasks()
tasks.append({"title": "Learn DP", "done": False})
save_tasks(tasks)
print(load_tasks())
""", "Real persistence must survive three cases: file missing, file corrupted, wrong shape. Handling all three (exists check, JSONDecodeError, isinstance) is what separates a demo from a usable app.")

code_add("Write Python code to dispatch actions with a dict instead of if-elif.", """\
def move_forward(state): return {**state, "pos": state["pos"] + 1}
def turn_left(state): return {**state, "dir": (state["dir"] - 1) % 4}
def status(state): return f"pos={state['pos']} dir={state['dir']}"

actions = {"forward": move_forward, "left": turn_left, "status": status}

state = {"pos": 0, "dir": 0}
for cmd in ("forward", "forward", "left", "status"):
    state = actions[cmd](state)
    print(cmd, "->", state)
# forward -> pos 1 / forward -> pos 2 / left -> dir 3 / status -> pos=2 dir=3
""", "A dict of functions (`dispatch table`) turns a growing if/elif chain into data you can extend, test and even load from config. New command = new entry, zero edits to the loop.")

with open(OUT, "w", encoding="utf-8") as f:
    seen = set()
    count = 0
    for q, a in L:
        if (q, a) in seen:
            continue
        seen.add((q, a))
        f.write(json.dumps({"user": q, "assistant": a}, ensure_ascii=False) + "\n")
        count += 1
print(f"wrote {count} Python lessons to {OUT}")
