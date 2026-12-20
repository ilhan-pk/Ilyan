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
