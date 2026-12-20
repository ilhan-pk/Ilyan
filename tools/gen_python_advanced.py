#!/usr/bin/env python3
"""Generate python_advanced.jsonl: complex Python mastery lessons.

Run:  python tools/gen_python_advanced.py
These are held-out-style interview and production lessons: typing, descriptors,
async, concurrency, performance, testing, packaging, algorithms and CPython
internals. They are rehearsed in every training batch with the basic pool.
"""
import json

OUT = "python_advanced.jsonl"
L = []


def add(q, a):
    L.append((q.strip(), a.strip()))


# ------------------------------------------------------------------ typing
add("What are generics in Python?", r'''Generics let a function or class work with any type while keeping type information:

```python
from typing import TypeVar

T = TypeVar("T")

def first(items: list[T]) -> T:
    return items[0]
```

Python 3.12 adds the shorter syntax `def first[T](items: list[T]) -> T:` and `class Box[T]:`.''')
add("What is typing.Protocol?", r'''`Protocol` defines structural typing: any object with the right methods matches, no inheritance needed:

```python
from typing import Protocol

class Reader(Protocol):
    def read(self) -> str: ...

def load(source: Reader) -> str:
    return source.read()
```

Add `@runtime_checkable` only if you need `isinstance` checks.''')
add("What is a TypedDict?", r'''`TypedDict` types a dictionary with fixed keys:

```python
from typing import TypedDict

class User(TypedDict):
    name: str
    age: int

user: User = {"name": "Ilhan", "age": 20}
```

It is checked statically, not at runtime.''')
add("What is typing.Literal?", r'''`Literal` restricts a value to specific constants:

```python
from typing import Literal

def set_mode(mode: Literal["read", "write"]) -> None: ...
```

Type checkers reject other strings, which is great for flags and API options.''')
add("What is typing.overload?", r'''`@overload` describes several accepted signatures for one implementation:

```python
from typing import overload

@overload
def parse(value: str) -> dict: ...
@overload
def parse(value: bytes) -> dict: ...

def parse(value: str | bytes) -> dict:
    return json.loads(value)
```

Only the implementation runs; the overloads are for type checkers.''')
add("What is typing.ParamSpec?", r'''`ParamSpec` preserves the parameters of a wrapped function in decorators:

```python
from typing import ParamSpec, TypeVar, Callable
from functools import wraps

P = ParamSpec("P")
R = TypeVar("R")

def logged(func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print("calling", func.__name__)
        return func(*args, **kwargs)
    return wrapper
```''')
add("What is typing.Annotated?", r'''`Annotated` attaches metadata to a type without changing it:

```python
from typing import Annotated
from pydantic import Field

Age = Annotated[int, Field(ge=0, le=150)]
```

Frameworks such as FastAPI and pydantic read the metadata for validation.''')
add("What is typing.Final?", r'''`Final` marks a name that must not be reassigned:

```python
from typing import Final

MAX_RETRIES: Final = 3
```

Type checkers report later assignments as errors.''')
add("What is typing.TypeGuard?", r'''`TypeGuard` tells the type checker that a function narrows a type:

```python
from typing import TypeGuard

def is_str_list(values: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(v, str) for v in values)
```

After `if is_str_list(items):`, the checker treats `items` as `list[str]`.''')
add("What is typing.Self?", r'''`Self` means the current class, which matters for methods that return a new instance:

```python
from typing import Self

class Builder:
    def add(self, item: str) -> Self:
        self.items.append(item)
        return self
```

Subclasses then get the correct return type.''')
add("How do I type a callback function?", r'''Use `Callable`:

```python
from collections.abc import Callable

Handler = Callable[[str, int], bool]

def register(handler: Handler) -> None: ...
```

For keyword arguments or complex signatures, define a `Protocol` instead.''')
add("What is a type alias in Python 3.12?", r'''Use the `type` statement:

```python
type Vector = list[float]
type Handler = Callable[[str], None]
```

It creates a real type alias and works with forward references.''')
add("How do I run mypy on a project?", r'''Install it and run it over the package:

```bash
pip install mypy
mypy src/
```

Start with `--ignore-missing-imports`, then tighten with `strict = true` in `pyproject.toml`. Pyright is a fast alternative.''')
add("What is type narrowing?", r'''Type narrowing is when a check proves a value has a more specific type:

```python
def show(value: str | None) -> str:
    if value is None:
        return "missing"
    return value.upper()   # checker knows value is str here
```

`isinstance`, `is None`, `in`, and `assert` all narrow types.''')
add("How do I type a dictionary with unknown keys?", r'''Use `dict[str, int]` when keys and values are uniform. For a JSON-like structure use `Mapping[str, object]`, or define recursive aliases with `TypedDict` for known shapes.''')

# --------------------------------------------------------------- dataclasses
add("How do I give a dataclass a mutable default?", r'''Use `field(default_factory=...)`:

```python
from dataclasses import dataclass, field

@dataclass
class Config:
    name: str
    tags: list[str] = field(default_factory=list)
```

A plain `= []` is rejected because it would be shared by every instance.''')
add("What does dataclass(slots=True) do?", r'''It generates `__slots__`, which blocks arbitrary attributes and saves memory:

```python
@dataclass(slots=True)
class Point:
    x: int
    y: int
```

Use it for many small objects; it also makes attribute access slightly faster.''')
add("What does dataclass(kw_only=True) do?", r'''It makes all fields keyword-only, which prevents argument-order mistakes:

```python
@dataclass(kw_only=True)
class User:
    name: str
    age: int

User(name="Ilhan", age=20)
```''')
add("What is __post_init__ in a dataclass?", r'''`__post_init__` runs after the generated `__init__`, for validation or derived fields:

```python
@dataclass
class Range:
    low: int
    high: int

    def __post_init__(self):
        if self.low > self.high:
            raise ValueError("low must be <= high")
```''')
add("How do I inherit from a dataclass?", r'''Subclasses inherit fields in order; fields without defaults cannot follow fields with defaults:

```python
@dataclass
class Base:
    name: str

@dataclass
class User(Base):
    age: int = 0
```''')
add("What is dataclasses.replace?", r'''It returns a copy with some fields changed:

```python
from dataclasses import replace
new = replace(user, age=21)
```

It is clearer than manually copying and is safe for frozen dataclasses.''')
add("What is the difference between asdict and astuple?", r'''`asdict()` converts a dataclass to a deep dictionary; `astuple()` converts it to a tuple. Both recurse into nested dataclasses, lists and dicts.''')

# -------------------------------------------------------------- descriptors
add("What is a descriptor in Python?", r'''A descriptor is an object that defines `__get__`, `__set__` or `__delete__`. Attribute access calls those methods. `property`, `classmethod`, `staticmethod` and ORM fields are descriptors.''')
add("How do I write a reusable validated attribute?", r'''Use a descriptor:

```python
class Positive:
    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value):
        if value <= 0:
            raise ValueError("must be positive")
        obj.__dict__[self.name] = value
```

`__set_name__` records the attribute name automatically.''')
add("What is __set_name__?", r'''`__set_name__` is called when a descriptor is assigned inside a class body. It receives the owning class and attribute name, so the descriptor does not need the name hard-coded.''')
add("What is __init_subclass__?", r'''`__init_subclass__` runs whenever a class is subclassed. It is a simpler alternative to a metaclass for registration and validation:

```python
class Plugin:
    registry = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Plugin.registry[cls.__name__] = cls
```''')
add("What is a metaclass?", r'''A metaclass is the class of a class; it controls class creation by overriding `__new__` or `__init__` on a subclass of `type`. Prefer `__init_subclass__`, class decorators or composition unless you build a framework.''')
add("What is the difference between __getattr__ and __getattribute__?", r'''`__getattribute__` runs for every attribute access and is easy to break. `__getattr__` runs only when normal lookup fails, which is the safe hook for dynamic attributes.''')
add("What is __slots__?", r'''`__slots__` declares fixed instance attributes and removes the per-instance `__dict__`:

```python
class Point:
    __slots__ = ("x", "y")
```

It saves memory and speeds up access, but blocks new attributes and complicates multiple inheritance.''')
add("How does property work internally?", r'''`property` is a descriptor: `fget`, `fset` and `fdel` are called by `__get__`, `__set__` and `__delete__`. That is why a property can validate assignment without changing attribute syntax.''')

# ----------------------------------------------------- decorators / context
add("How do I write a decorator that takes arguments?", r'''Add one more layer:

```python
import functools

def retry(times: int):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(times):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    if attempt == times - 1:
                        raise
        return wrapper
    return decorator

@retry(times=3)
def fetch(): ...
```''')
add("How do I write a class-based decorator?", r'''Implement `__call__`:

```python
class CountCalls:
    def __init__(self, func):
        self.func = func
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.func(*args, **kwargs)
```

Use `functools.update_wrapper(self, func)` to keep metadata.''')
add("How do I decorate an async function?", r'''The wrapper must also be async and await the function:

```python
import functools

def logged(func):
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        print("start", func.__name__)
        try:
            return await func(*args, **kwargs)
        finally:
            print("end", func.__name__)
    return wrapper
```''')
add("What is contextlib.ExitStack?", r'''`ExitStack` manages a dynamic number of context managers:

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(name)) for name in names]
```

They are closed in reverse order even if one fails.''')
add("What is contextlib.ContextDecorator?", r'''It lets one context manager also be used as a decorator:

```python
from contextlib import ContextDecorator

class Timer(ContextDecorator):
    def __enter__(self): ...
    def __exit__(self, *exc): ...
```

Then both `with Timer():` and `@Timer()` work.''')
add("How do I make a reentrant context manager?", r'''Track a depth counter and only acquire or release the resource at the outermost level. `contextlib.contextmanager` generators are not reentrant by default.''')

# --------------------------------------------------------- generators / iter
add("What does yield from do?", r'''`yield from iterable` delegates to another iterator and forwards `send`, `throw` and `close`:

```python
def chain(*iterables):
    for it in iterables:
        yield from it
```

It also returns the sub-generator's return value.''')
add("How do I send values into a generator?", r'''Use `yield` as an expression and call `.send(value)`:

```python
def accumulator():
    total = 0
    while True:
        value = yield total
        total += value

gen = accumulator()
next(gen)
gen.send(5)
```

Prime the generator with `next()` before the first `send`.''')
add("How do I build a generator pipeline?", r'''Chain small generators so data flows lazily:

```python
def read(path):
    with open(path) as f:
        yield from f

def strip(lines):
    for line in lines:
        yield line.strip()

for line in strip(read("data.txt")):
    print(line)
```

Memory stays constant even for huge files.''')
add("What is the difference between a generator and an iterator?", r'''An iterator implements `__iter__` and `__next__`. A generator is a convenient way to create an iterator with `yield`; every generator is an iterator, but not every iterator is a generator.''')
add("How do I write an infinite generator safely?", r'''Use `yield` inside an endless loop and consume it with `islice` or a break:

```python
import itertools

def naturals():
    n = 0
    while True:
        yield n
        n += 1

print(list(itertools.islice(naturals(), 5)))
```

Never call `list()` on an infinite generator.''')

# -------------------------------------------------------------------- async
add("What is asyncio.TaskGroup?", r'''`TaskGroup` is structured concurrency: all tasks finish before the block exits, and one failure cancels the rest:

```python
async with asyncio.TaskGroup() as tg:
    a = tg.create_task(fetch(1))
    b = tg.create_task(fetch(2))
```

It replaces bare `gather` for new code.''')
add("What is the difference between asyncio.gather and TaskGroup?", r'''`gather` waits for all tasks but leaves others running when one fails unless you cancel them. `TaskGroup` cancels siblings on the first error and raises an `ExceptionGroup`. Prefer `TaskGroup` for structured concurrency.''')
add("How do I limit concurrency in asyncio?", r'''Use a semaphore:

```python
sem = asyncio.Semaphore(10)

async def fetch(url):
    async with sem:
        return await client.get(url)
```

It caps in-flight requests and protects the server and your memory.''')
add("How do I cancel an asyncio task?", r'''Call `task.cancel()` and await it; handle `asyncio.CancelledError` only for cleanup, then re-raise:

```python
task.cancel()
try:
    await task
except asyncio.CancelledError:
    cleanup()
    raise
```

Never swallow cancellation silently.''')
add("How do I add a timeout in asyncio?", r'''Use `asyncio.timeout` on Python 3.11+:

```python
async with asyncio.timeout(5):
    await work()
```

Older code uses `asyncio.wait_for(work(), timeout=5)`.''')
add("What does asyncio.shield do?", r'''`shield` protects an inner task from cancellation of the outer task. The outer await is cancelled, but the shielded task keeps running. Use it for critical writes that must finish.''')
add("How do I run blocking code from async?", r'''Use `asyncio.to_thread` for blocking I/O, or a process pool for CPU work:

```python
result = await asyncio.to_thread(requests.get, url, timeout=5)
```

Never call `time.sleep` or a blocking database driver directly on the event loop.''')
add("What is an async context manager?", r'''A class with `__aenter__` and `__aexit__`, used with `async with`, or an `@asynccontextmanager` generator:

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def session():
    s = await connect()
    try:
        yield s
    finally:
        await s.close()
```''')
add("What is an async iterator?", r'''A class with `__aiter__` and `__anext__`, consumed with `async for`. Async generators (`async def` with `yield`) create them automatically.''')
add("How do I handle errors from several async tasks?", r'''Use `TaskGroup` and catch `ExceptionGroup`, or `gather(..., return_exceptions=True)`:

```python
results = await asyncio.gather(*tasks, return_exceptions=True)
errors = [r for r in results if isinstance(r, Exception)]
```

Then decide whether one failure should cancel everything.''')
add("How do I test async code?", r'''Use `pytest-asyncio` or `anyio`:

```python
import pytest

@pytest.mark.asyncio
async def test_fetch():
    assert await fetch(1) == 1
```

Set `asyncio_mode = "auto"` in `pyproject.toml` to avoid marking every test.''')
add("What is structured concurrency?", r'''A design where child tasks cannot outlive their parent scope. `asyncio.TaskGroup` and Trio nurseries implement it: when the block exits, every child is finished or cancelled, which prevents leaked tasks.''')
add("What is the asyncio event loop?", r'''The event loop runs coroutines, schedules callbacks and handles I/O readiness on one thread. `asyncio.run(main())` creates a loop, runs the main coroutine and closes the loop.''')

# -------------------------------------------------------------- concurrency
add("What is the GIL?", r'''The Global Interpreter Lock lets only one thread execute Python bytecode at a time in CPython. It simplifies memory management but limits CPU-bound threads. Use processes, native extensions or numpy for CPU parallelism; threads still help with I/O.''')
add("What is free-threaded Python?", r'''Python 3.13 ships an optional free-threaded build (`python3.13t`) without the GIL. It allows true parallel threads but is experimental, slower for some single-threaded code, and many C extensions are not ready yet.''')
add("What is the difference between Lock and RLock?", r'''`Lock` can be acquired once; a second acquire by the same thread deadlocks. `RLock` is reentrant and tracks the owning thread and recursion depth, so the same thread can acquire it again.''')
add("How do I wait for several futures?", r'''Use `concurrent.futures.as_completed`:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor() as pool:
    futures = [pool.submit(fetch, url) for url in urls]
    for future in as_completed(futures):
        print(future.result())
```

`as_completed` yields results in completion order, not submission order.''')
add("What is a race condition in Python?", r'''Two threads read and write shared state without synchronization, so the result depends on timing. Protect the critical section with a `threading.Lock`, or avoid shared mutable state.''')
add("How do I share data between processes?", r'''Use `multiprocessing.Queue`, `Pipe`, `Value`, `Array`, or a manager. Processes do not share memory like threads, so data is pickled across the boundary.''')
add("When should I use processes instead of threads?", r'''Use processes for CPU-bound Python work (parsing, number crunching) because each process has its own GIL. Use threads for I/O-bound work, where waiting releases the GIL.''')
add("What is a deadlock?", r'''Threads wait forever for locks held by each other. Prevent it by acquiring locks in a fixed global order, using timeouts, and keeping locked sections short.''')
add("What is concurrent.futures.ProcessPoolExecutor?", r'''It runs calls in worker processes and returns futures:

```python
from concurrent.futures import ProcessPoolExecutor

if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        print(list(pool.map(square, range(10))))
```

Arguments and results must be picklable, and the main guard is required on Windows.''')

# -------------------------------------------------------------- performance
add("How do I profile Python code properly?", r'''Start with `cProfile` for function costs, then `py-spy` or `scalene` for line-level and native stacks:

```bash
python -m cProfile -s cumtime script.py
py-spy record -o profile.svg -- python script.py
```

Optimise the measured hot path, not guesses.''')
add("How do I find a memory leak in Python?", r'''Use `tracemalloc` snapshots, `gc.get_objects()`, and `objgraph`:

```python
import tracemalloc
tracemalloc.start()
# run workload
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics("lineno")[:10]:
    print(stat)
```

Common causes are global caches, closures, unclosed resources and reference cycles.''')
add("How do I speed up numeric Python?", r'''Use numpy vectorisation instead of Python loops, choose the right dtype, avoid copies, and keep arrays contiguous. For extreme cases use numba, Cython, Rust or C extensions.''')
add("What is numpy broadcasting?", r'''Broadcasting lets arrays with compatible shapes combine without copying:

```python
a = np.array([[1], [2], [3]])   # shape (3, 1)
b = np.array([10, 20])          # shape (2,)
print(a + b)                     # shape (3, 2)
```

Dimensions are compared from the right; size 1 stretches to match.''')
add("What is the difference between a numpy view and a copy?", r'''A view shares the underlying buffer; a copy allocates new memory. Slicing usually returns a view, while fancy indexing returns a copy. Use `.base` to check and `np.shares_memory()` to test.''')
add("How do I cache expensive function results?", r'''Use `functools.cache` for unbounded memoisation or `lru_cache(maxsize=...)` for a bounded cache. Arguments must be hashable. For cross-process or persistent caches use Redis or diskcache.''')
add("Why is string concatenation in a loop slow?", r'''Strings are immutable, so each `+` creates a new string and copies both. Collect parts in a list and use `"".join(parts)` once.''')
add("How do I make Python startup faster?", r'''Avoid heavy imports at module top level, lazy-import optional dependencies, use `python -X importtime` to find slow imports, and keep CLI entry points small.''')
add("What is functools.lru_cache vs functools.cache?", r'''`lru_cache(maxsize=N)` evicts least-recently-used entries; `cache` is `lru_cache(maxsize=None)` and never evicts. Use `cache` for small pure functions and a bounded cache for large or user-driven inputs.''')

# ----------------------------------------------------------------- testing
add("How do I parametrize a pytest test?", r'''Use `@pytest.mark.parametrize`:

```python
import pytest

@pytest.mark.parametrize("a,b,expected", [(2, 3, 5), (0, 0, 0), (-1, 1, 0)])
def test_add(a, b, expected):
    assert add(a, b) == expected
```

Each case runs as a separate test with a clear id.''')
add("What are pytest fixture scopes?", r'''`function` (default), `class`, `module`, `package` and `session`. A session fixture is created once for the whole run; use it for expensive setup such as a database container.''')
add("What is conftest.py?", r'''`conftest.py` holds fixtures and hooks shared by tests in that directory and below. It is discovered automatically, so tests do not import it.''')
add("What is the difference between mock.patch and monkeypatch?", r'''`unittest.mock.patch` replaces an object and records calls, with rich assertions. `pytest.monkeypatch` is a lightweight fixture for temporary attribute, environment or dictionary changes, restored automatically.''')
add("Where should I patch an imported function?", r'''Patch where it is looked up, not where it is defined. If `app.py` does `from lib import fetch`, patch `app.fetch`, not `lib.fetch`.''')
add("What is property-based testing?", r'''Hypothesis generates many inputs and checks invariants:

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sort_is_ordered(values):
    assert sorted(values) == sorted(sorted(values))
```

It finds edge cases you would not write by hand.''')
add("How do I measure test coverage?", r'''Run `pytest --cov=myapp --cov-report=term-missing`. Coverage shows untested lines, not correctness; combine it with meaningful assertions and mutation testing.''')
add("What is a flaky test?", r'''A test that passes and fails without code changes, usually from time, randomness, network, shared state or ordering. Fix the root cause: freeze time, seed randomness, isolate state, and avoid real network calls.''')
add("How do I test code that uses the current time?", r'''Inject a clock or freeze time with `freezegun`:

```python
from freezegun import freeze_time

@freeze_time("2026-01-01")
def test_expiry():
    assert is_expired("2025-12-31")
```

Prefer passing `now` as a parameter for new code.''')
add("What is a test double?", r'''A generic term for a fake dependency: stub (returns canned data), mock (records calls), fake (working lightweight implementation) and spy (wraps the real object).''')

# --------------------------------------------------------------- packaging
add("What is pyproject.toml?", r'''The standard project configuration file. It declares the build backend, metadata, dependencies and tool settings:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "myapp"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["requests>=2"]
```''')
add("What is the src layout?", r'''Put importable code in `src/myapp/` and tests in `tests/`. It prevents accidentally importing the working directory instead of the installed package and makes packaging behaviour realistic.''')
add("How do I add a command-line entry point?", r'''Declare it in `pyproject.toml`:

```toml
[project.scripts]
myapp = "myapp.cli:main"
```

After installation, `myapp` calls `myapp.cli.main()`.''')
add("What is a wheel?", r'''A built binary distribution (`.whl`) that pip installs without running a build. Pure-Python wheels are portable; compiled wheels are platform and Python-version specific.''')
add("What is uv?", r'''uv is a very fast Python package and project manager written in Rust. It replaces pip, pip-tools, virtualenv and often Poetry, with a lock file and reproducible installs:

```bash
uv init
uv add requests
uv run pytest
```''')
add("How do I pin dependencies for an application?", r'''Keep direct ranges in `pyproject.toml`, then generate a lock file with uv, Poetry or pip-tools. Commit the lock file so every environment installs identical versions.''')
add("How do I publish to PyPI?", r'''Build with `python -m build`, check with `twine check dist/*`, then `twine upload dist/*` using an API token. Use TestPyPI first and never commit credentials.''')
add("What is a namespace package?", r'''A package without `__init__.py` that can span multiple directories or distributions. It is useful for plugins, but regular packages are simpler unless you need to split a namespace.''')

# ------------------------------------------------------------- architecture
add("How do I apply SOLID in Python?", r'''Keep classes focused (single responsibility), depend on abstractions via `Protocol` or ABCs, prefer composition, and inject collaborators instead of constructing them inside. Python's duck typing makes interfaces lightweight.''')
add("What is dependency injection in Python?", r'''Pass dependencies into a function or class instead of creating them inside:

```python
def send_report(sender, text):
    sender(text)
```

FastAPI's `Depends` and pytest fixtures are built-in dependency injection systems.''')
add("What is the repository pattern?", r'''Wrap data access behind an interface so business logic does not depend on SQL or an ORM:

```python
class UserRepository(Protocol):
    def get(self, user_id: int) -> User | None: ...
    def add(self, user: User) -> None: ...
```

Tests can use an in-memory implementation.''')
add("What is a plugin system in Python?", r'''Define a protocol, discover implementations through entry points or a registry, and call them through the interface:

```python
from importlib.metadata import entry_points

for ep in entry_points(group="myapp.plugins"):
    plugin = ep.load()
```

This keeps the core independent of plugins.''')
add("What is hexagonal architecture?", r'''Put domain logic in the centre and treat web, database and external APIs as adapters at the edge. Dependencies point inward, so the domain can be tested without infrastructure.''')
add("How do I avoid circular imports?", r'''Move shared types to a third module, import inside the function that needs it, or restructure so dependencies flow one way. Circular imports usually mean two modules are too tightly coupled.''')
add("What is the difference between composition and inheritance?", r'''Inheritance models "is a"; composition models "has a". Prefer composition when you only need behaviour, because it is easier to change and test and avoids fragile base classes.''')
add("What is a service layer?", r'''A layer that coordinates domain objects and repositories for one use case, such as `register_user`. It keeps views and CLI handlers thin and makes transactions explicit.''')

# ----------------------------------------------------- algorithms / data
add("How do I use a heap in Python?", r'''Use `heapq`, which is a min-heap:

```python
import heapq

heap = []
heapq.heappush(heap, 5)
smallest = heapq.heappop(heap)
largest_three = heapq.nlargest(3, values)
```

For a max-heap push negated values.''')
add("How do I implement an LRU cache?", r'''Use `OrderedDict` or `functools.lru_cache`:

```python
from collections import OrderedDict

class LRU:
    def __init__(self, size):
        self.size = size
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.size:
            self.data.popitem(last=False)
```''')
add("How do I write breadth-first search in Python?", r'''Use a deque as the queue and a visited set:

```python
from collections import deque

def bfs(graph, start):
    seen = {start}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen
```''')
add("How do I write depth-first search iteratively?", r'''Use a stack:

```python
def dfs(graph, start):
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph[node] - seen)
    return seen
```

Recursion is shorter but hits the recursion limit on deep graphs.''')
add("How do I implement Dijkstra's algorithm?", r'''Use a min-heap of `(distance, node)` and relax edges:

```python
import heapq

def dijkstra(graph, start):
    dist = {start: 0}
    heap = [(0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist.get(node, float("inf")):
            continue
        for nxt, weight in graph[node]:
            nd = d + weight
            if nd < dist.get(nxt, float("inf")):
                dist[nxt] = nd
                heapq.heappush(heap, (nd, nxt))
    return dist
```''')
add("How do I detect a cycle in a directed graph?", r'''Use DFS colours or Kahn's topological sort. If topological sort cannot remove all nodes, a cycle exists.''')
add("What is union-find?", r'''A disjoint-set structure with `find` and `union`, used for connectivity and Kruskal's algorithm. Path compression and union by rank make operations almost constant time.''')
add("How do I use binary search on the answer?", r'''Write a predicate that is monotonic, then binary search the smallest value where it becomes true:

```python
def first_true(lo, hi, ok):
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

This solves "minimum capacity", "minimum days" and similar problems.''')
add("What is the sliding window technique?", r'''Maintain a window `[left, right]` and update a running state as `right` grows, shrinking from `left` while the window is invalid. It turns many O(n^2) substring and subarray problems into O(n).''')
add("What is dynamic programming?", r'''Solve a problem by combining solutions to overlapping subproblems. Use memoisation for top-down recursion or a table for bottom-up. Define the state, transition and base case explicitly.''')
add("How do I memoise a recursive function?", r'''Use `functools.cache`:

```python
from functools import cache

@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```

Arguments must be hashable; clear with `fib.cache_clear()`.''')
add("What is backtracking?", r'''Build a solution incrementally, recurse, then undo the choice. Prune branches that cannot succeed. It is the standard approach for permutations, combinations, Sudoku and N-Queens.''')
add("How do I find the top K frequent elements?", r'''Count with `Counter`, then use `heapq.nlargest`:

```python
from collections import Counter
import heapq

top = heapq.nlargest(k, counts, key=counts.get)
```

This is O(n log k), better than sorting everything for small k.''')

# --------------------------------------------------------------- CPython
add("How can I see Python bytecode?", r'''Use `dis`:

```python
import dis
dis.dis(my_function)
```

Bytecode shows what the interpreter actually executes and helps explain performance surprises.''')
add("How does CPython manage memory?", r'''Reference counting frees objects when the count reaches zero. A cyclic garbage collector finds reference cycles. Small objects come from arenas and pools; large objects use malloc.''')
add("What is the difference between reference counting and garbage collection?", r'''Reference counting is immediate and handles most objects. The cyclic GC periodically finds groups that reference each other and cannot reach zero, then collects them.''')
add("What is a weak reference?", r'''A reference that does not keep an object alive:

```python
import weakref

ref = weakref.ref(obj)
target = ref()   # None after obj is collected
```

Use `WeakValueDictionary` for caches that should not prevent cleanup.''')
add("Why should I avoid __del__?", r'''`__del__` timing is unpredictable, can run during interpreter shutdown, and can resurrect objects or create cycles. Use context managers and explicit `close()` methods instead.''')
add("What is a C extension?", r'''A module written in C, C++ or Rust that exposes the Python C API for speed or access to native libraries. Tools such as pybind11, Cython, cffi and PyO3 reduce the boilerplate.''')
add("What is PyPy?", r'''An alternative Python implementation with a JIT compiler. It can be much faster for long-running pure-Python code, but C extensions may lag behind CPython support.''')
add("What is sys.setrecursionlimit?", r'''It changes the maximum Python call depth. Raising it too far can crash the process with a C stack overflow; prefer converting deep recursion to an explicit stack or increasing the thread stack size carefully.''')
add("What is sys.intern?", r'''`sys.intern(text)` returns a canonical string so equal strings share one object. It saves memory and speeds up dictionary lookups when many identical strings are created dynamically.''')
add("How do I find the size of an object in memory?", r'''`sys.getsizeof(obj)` gives the object's own size, not referenced objects. Use `tracemalloc` or `pympler.asizeof` for a deep estimate.''')

# ------------------------------------------------------------------- data
add("How do I merge two pandas DataFrames?", r'''Use `merge`:

```python
merged = orders.merge(customers, on="customer_id", how="left")
```

Choose `how="inner"`, `"left"`, `"right"` or `"outer"` deliberately, and check row counts after the merge.''')
add("How do I group and aggregate in pandas?", r'''Use `groupby` with named aggregation:

```python
summary = df.groupby("team").agg(
    avg_score=("score", "mean"),
    total=("score", "sum"),
    count=("score", "size"),
)
```

Avoid Python loops over rows; vectorised operations are far faster.''')
add("How do I speed up pandas?", r'''Use vectorised operations, categorical dtypes for repeated strings, smaller numeric dtypes, `read_parquet` instead of CSV, and avoid `apply` on large frames. For bigger-than-memory data use polars, DuckDB or chunked processing.''')
add("What is polars?", r'''A fast DataFrame library written in Rust with a columnar, multithreaded engine and lazy queries. It has a different API from pandas and often uses less memory on large data.''')
add("How do I use SQLAlchemy 2.0?", r'''Use typed ORM models and sessions:

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

with Session(engine) as session:
    users = session.scalars(select(User).where(User.active.is_(True))).all()
```

Always use parameters or ORM expressions, never string-formatted SQL.''')
add("What is FastAPI dependency injection?", r'''`Depends` declares a dependency that FastAPI builds per request:

```python
from fastapi import Depends

def get_db():
    with Session(engine) as session:
        yield session

@app.get("/users")
def users(db: Session = Depends(get_db)):
    return db.scalars(select(User)).all()
```

It is easy to override in tests.''')
add("What is pydantic v2?", r'''A fast data-validation library using type hints and Rust core:

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str = Field(min_length=1)
    age: int = Field(ge=0)
```

Use `model_validate()` and `model_dump()` instead of the old `parse_obj()` and `dict()`.''')
add("How do I process a huge CSV without loading it all?", r'''Read it in chunks or use a streaming parser:

```python
import pandas as pd

for chunk in pd.read_csv("big.csv", chunksize=100_000):
    process(chunk)
```

For pure Python use `csv.reader` and process row by row.''')
add("What is an ETL pipeline?", r'''Extract data from sources, transform and validate it, then load it into a warehouse or database. Make each stage idempotent, log row counts, and handle retries and partial failures.''')

# ---------------------------------------------------------------- security
add("How do I prevent SQL injection in Python?", r'''Use parameterised queries:

```python
cur.execute("SELECT * FROM users WHERE name = ?", (name,))
```

Never build SQL with f-strings or `%` from user input, and use an ORM or query builder where possible.''')
add("How do I avoid shell injection?", r'''Pass an argument list and avoid `shell=True`:

```python
subprocess.run(["git", "log", "--oneline"], check=True)
```

If you must use a shell, quote and validate every value, or avoid it entirely.''')
add("Why is pickle dangerous?", r'''Unpickling can execute arbitrary code through `__reduce__`. Never unpickle data from an untrusted source; use JSON, MessagePack or another data-only format.''')
add("Why is eval dangerous?", r'''`eval` and `exec` run arbitrary code. Use `ast.literal_eval` for literals, a parser for expressions, or a restricted interpreter. Never pass user input to `eval`.''')
add("How do I store passwords safely?", r'''Use a slow, salted password hash such as Argon2id or bcrypt:

```python
from argon2 import PasswordHasher

ph = PasswordHasher()
hashed = ph.hash(password)
ph.verify(hashed, attempt)
```

Never store plaintext or fast hashes such as MD5 or SHA-256.''')
add("How do I generate secure tokens?", r'''Use `secrets`, not `random`:

```python
import secrets
token = secrets.token_urlsafe(32)
```

`random` is predictable and unsuitable for security.''')
add("What is path traversal?", r'''An attacker supplies `../../etc/passwd` to escape the intended directory. Resolve the path and verify it stays inside the allowed root:

```python
from pathlib import Path
root = Path("/srv/files").resolve()
target = (root / user_path).resolve()
if not target.is_relative_to(root):
    raise ValueError("invalid path")
```''')

# --------------------------------------------------------------- debugging
add("How do I debug a Python process that is stuck?", r'''Use `py-spy dump --pid PID` to see every thread's stack without restarting. For asyncio, enable debug mode and inspect pending tasks. `faulthandler.dump_traceback_later()` also prints stacks on timeout.''')
add("How do I log an exception with its traceback?", r'''Use `logging.exception` inside an `except` block:

```python
try:
    risky()
except Exception:
    logging.exception("risky failed")
```

It records the message and full traceback at ERROR level.''')
add("What is faulthandler?", r'''A stdlib module that dumps Python tracebacks on crashes or timeouts:

```python
import faulthandler
faulthandler.enable()
faulthandler.dump_traceback_later(30, repeat=True)
```

It is invaluable for segfaults and deadlocks.''')
add("How do I debug asyncio?", r'''Run with `PYTHONASYNCIODEBUG=1` or `asyncio.run(main(), debug=True)`. It warns about slow callbacks and never-awaited coroutines. `asyncio.all_tasks()` shows what is still pending.''')
add("How do I find a deadlock in Python?", r'''Dump thread stacks with `faulthandler` or `py-spy dump`. Look for threads waiting on locks in inconsistent order. Reproduce with fewer threads and add lock timeouts.''')
add("What is python -X dev?", r'''It enables development mode: extra warnings, debug allocator hooks and asyncio debug checks. Use it in CI and while debugging; it is slower than normal mode.''')
add("How do I bisect a regression?", r'''Write a small failing test, then use `git bisect` to find the first bad commit. Automate it with `git bisect run pytest tests/test_regression.py`.''')

# ------------------------------------------------------------ code quality
add("How do I configure ruff?", r'''Put settings in `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM"]
```

Run `ruff check .` and `ruff format .`; it replaces many linters and is very fast.''')
add("How do I enforce types in CI?", r'''Run mypy or pyright in CI:

```bash
mypy src/
```

Start with the package code, fix errors incrementally, and enable `strict` once the codebase is ready.''')
add("What is pre-commit?", r'''A tool that runs checks before each commit:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.0
    hooks:
      - id: ruff
      - id: ruff-format
```

It keeps formatting, linting and secrets checks consistent for every contributor.''')
add("What is mutation testing?", r'''A tool changes your code slightly and checks whether tests fail. Surviving mutants show weak tests. `mutmut` and `cosmic-ray` are Python options.''')
add("How do I reduce function complexity?", r'''Extract helpers, replace deep nesting with early returns, use guard clauses, and separate pure logic from I/O. Measure with radon or ruff's complexity rules.''')

# --------------------------------------------------------- Python versions
add("What is new in Python 3.11?", r'''Faster CPython, `ExceptionGroup` and `except*`, `asyncio.TaskGroup`, `tomllib`, `Self` typing, and better error messages with precise traceback locations.''')
add("What is new in Python 3.12?", r'''PEP 695 type parameter syntax (`def f[T]()`), the `type` alias statement, `@override`, f-string grammar improvements, and per-interpreter GIL support.''')
add("What is new in Python 3.13?", r'''An experimental free-threaded build without the GIL, an experimental JIT, improved error messages, and `locals()` semantics changes. Check that your C extensions support it before production use.''')
add("What is new in Python 3.14?", r'''Deferred evaluation of annotations (PEP 649), template strings (t-strings), `except` without parentheses improvements, and further free-threading work. Verify library support before upgrading.''')
add("What is the difference between a list and a deque?", r'''A list is fast at the end but O(n) at the front. `collections.deque` is O(1) at both ends and is the right choice for queues and sliding windows.''')
add("What is the difference between deepcopy and pickle round-trip?", r'''`copy.deepcopy` preserves Python object structure in memory. Pickle serialises to bytes and back, which can break identity, handles fewer types, and is unsafe for untrusted data.''')
add("How do I write a Python package with a CLI and tests?", r'''Use a src layout, `pyproject.toml`, an entry point, pytest tests, ruff and mypy. Build with `python -m build`, test the wheel in a clean venv, and publish with twine or uv.''')
add("What is the best way to learn advanced Python?", r'''Read the official language reference and stdlib docs, study real libraries (pytest, requests, FastAPI, SQLAlchemy), write tests first, profile real programs, and build projects that force you to use typing, async, packaging and concurrency.''')

with open(OUT, "w", encoding="utf-8") as f:
    seen = set()
    count = 0
    for q, a in L:
        if (q, a) in seen:
            continue
        seen.add((q, a))
        f.write(json.dumps({"user": q, "assistant": a}, ensure_ascii=False) + "\n")
        count += 1
print(f"wrote {count} advanced Python lessons to {OUT}")
