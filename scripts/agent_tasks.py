"""12 small coding-agent tasks. Each has starter files, tests, and a reference solution.

`python agent_tasks.py` checks every task: tests must fail on the starter and pass on the solution.
"""

TASKS = []


def task(name, prompt, starter, tests, solution):
    TASKS.append(dict(name=name, prompt=prompt.strip(), starter=starter, tests=tests, solution=solution))


# 1 ---------------------------------------------------------------------------------------------
task(
    "binsearch-bugfix",
    "search.py has bugs. find_first / find_last / count work on a sorted list that may contain "
    "duplicates. Fix search.py so that tests/test_search.py passes. Do not edit the tests.",
    {"search.py": r'''
def find_first(xs, target):
    """Index of the first occurrence of target in sorted list xs, or -1."""
    lo, hi = 0, len(xs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def find_last(xs, target):
    """Index of the last occurrence of target in sorted list xs, or -1."""
    i = find_first(xs, target)
    while i < len(xs) and xs[i + 1] == target:
        i += 1
    return i


def count(xs, target):
    """Number of occurrences of target in sorted list xs."""
    return find_last(xs, target) - find_first(xs, target) + 1
'''},
    {"tests/test_search.py": r'''
from search import find_first, find_last, count


def test_first_with_duplicates():
    xs = [1, 2, 2, 2, 2, 2, 3, 5, 5]
    assert find_first(xs, 2) == 1
    assert find_first(xs, 5) == 7
    assert find_first(xs, 1) == 0


def test_last_with_duplicates():
    xs = [1, 2, 2, 2, 2, 2, 3, 5, 5]
    assert find_last(xs, 2) == 5
    assert find_last(xs, 5) == 8
    assert find_last(xs, 3) == 6


def test_absent_and_empty():
    assert find_first([], 1) == -1
    assert find_last([], 1) == -1
    assert find_first([1, 3], 2) == -1
    assert find_last([1, 3], 2) == -1
    assert find_last([1, 3], 9) == -1


def test_count():
    xs = [1, 2, 2, 2, 2, 2, 3, 5, 5]
    assert count(xs, 2) == 5
    assert count(xs, 4) == 0
    assert count([], 4) == 0
    assert count([7] * 1000, 7) == 1000


def test_large():
    xs = sorted([i // 3 for i in range(3000)])
    for t in (0, 1, 500, 999):
        assert find_first(xs, t) == xs.index(t)
        assert find_last(xs, t) == len(xs) - 1 - xs[::-1].index(t)
'''},
    {"search.py": r'''
from bisect import bisect_left, bisect_right


def find_first(xs, target):
    i = bisect_left(xs, target)
    return i if i < len(xs) and xs[i] == target else -1


def find_last(xs, target):
    i = bisect_right(xs, target) - 1
    return i if i >= 0 and xs[i] == target else -1


def count(xs, target):
    return bisect_right(xs, target) - bisect_left(xs, target)
'''},
)

# 2 ---------------------------------------------------------------------------------------------
task(
    "ttl-lru-cache",
    "Implement class TTLCache in cache.py as described in its docstring so that tests/test_cache.py "
    "passes. Do not edit the tests.",
    {"cache.py": r'''
import time


class TTLCache:
    """LRU cache with a per-entry time to live.

    TTLCache(capacity, ttl, clock=time.monotonic)
      - capacity must be >= 1, otherwise ValueError.
      - An entry expires when clock() - written_at >= ttl. Expired entries behave as absent.
      - get(key, default=None): returns the value or default. A hit makes the entry the most
        recently used but does NOT change its written_at time.
      - put(key, value): inserts or overwrites; sets written_at to now and makes the entry the
        most recently used. If the cache would exceed capacity, expired entries are removed
        first, and only then the least recently used entries, until it fits.
      - len(cache): number of entries that are not expired.
    """

    def __init__(self, capacity, ttl, clock=time.monotonic):
        raise NotImplementedError
'''},
    {"tests/test_cache.py": r'''
import pytest
from cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_lru_eviction():
    c = TTLCache(2, 10, Clock())
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 1 and c.get("c") == 3
    assert len(c) == 2


def test_expiry_boundary():
    clock = Clock()
    c = TTLCache(2, 10, clock)
    c.put("a", 1)
    clock.t = 9.9
    assert c.get("a") == 1
    clock.t = 10
    assert c.get("a") is None
    assert len(c) == 0


def test_put_refreshes_timestamp():
    clock = Clock()
    c = TTLCache(2, 10, clock)
    c.put("a", 1)
    clock.t = 5
    c.put("a", 2)
    clock.t = 12
    assert c.get("a") == 2
    clock.t = 15
    assert c.get("a") is None


def test_get_does_not_refresh_timestamp():
    clock = Clock()
    c = TTLCache(2, 10, clock)
    c.put("a", 1)
    clock.t = 5
    assert c.get("a") == 1
    clock.t = 10
    assert c.get("a") is None


def test_expired_removed_before_lru():
    clock = Clock()
    c = TTLCache(2, 10, clock)
    c.put("a", 1)
    clock.t = 6
    c.put("b", 2)
    clock.t = 7
    assert c.get("a") == 1  # a is now more recently used than b
    clock.t = 11  # a expired, b alive
    c.put("c", 3)
    assert c.get("b") == 2
    assert c.get("c") == 3
    assert len(c) == 2


def test_len_ignores_expired():
    clock = Clock()
    c = TTLCache(5, 10, clock)
    c.put("a", 1)
    clock.t = 5
    c.put("b", 2)
    clock.t = 10
    assert len(c) == 1


def test_default_and_validation():
    c = TTLCache(1, 10, Clock())
    assert c.get("x", "d") == "d"
    c.put("k", None)
    assert c.get("k", "d") is None
    with pytest.raises(ValueError):
        TTLCache(0, 10)
'''},
    {"cache.py": r'''
import time
from collections import OrderedDict

_MISSING = object()


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._d = OrderedDict()

    def _expired(self, key, now):
        return now - self._d[key][1] >= self.ttl

    def _purge(self):
        now = self.clock()
        for k in [k for k in self._d if self._expired(k, now)]:
            del self._d[k]

    def get(self, key, default=None):
        item = self._d.get(key, _MISSING)
        if item is _MISSING:
            return default
        if self._expired(key, self.clock()):
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return item[0]

    def put(self, key, value):
        self._d[key] = (value, self.clock())
        self._d.move_to_end(key)
        if len(self._d) > self.capacity:
            self._purge()
        while len(self._d) > self.capacity:
            self._d.popitem(last=False)

    def __len__(self):
        self._purge()
        return len(self._d)
'''},
)

# 3 ---------------------------------------------------------------------------------------------
task(
    "interval-merge-bugfix",
    "intervals.py is buggy. Fix it so that tests/test_intervals.py passes. Do not edit the tests.",
    {"intervals.py": r'''
def merge(intervals):
    """Merge overlapping or touching closed integer intervals.

    intervals: iterable of (a, b) tuples with a <= b, in any order. (1, 2) and (2, 3) touch and
    merge into (1, 3); (1, 2) and (3, 4) do not. Raises ValueError if any a > b.
    Returns a list of tuples sorted by start.
    """
    out = []
    for a, b in intervals:
        if out and a < out[-1][1]:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def total_length(intervals):
    """Sum of (b - a) over the merged intervals."""
    return sum(b - a for a, b in intervals)
'''},
    {"tests/test_intervals.py": r'''
import pytest
from intervals import merge, total_length


def test_unsorted_input():
    assert merge([(5, 7), (1, 3), (2, 4)]) == [(1, 4), (5, 7)]


def test_touching_merges():
    assert merge([(1, 2), (2, 3)]) == [(1, 3)]
    assert merge([(1, 2), (3, 4)]) == [(1, 2), (3, 4)]


def test_contained_interval():
    assert merge([(1, 10), (2, 3), (4, 5)]) == [(1, 10)]


def test_empty_and_single():
    assert merge([]) == []
    assert merge([(3, 3)]) == [(3, 3)]


def test_invalid():
    with pytest.raises(ValueError):
        merge([(1, 2), (5, 4)])


def test_accepts_generator_and_does_not_mutate():
    data = [(3, 4), (1, 2)]
    assert merge(x for x in data) == [(1, 2), (3, 4)]
    assert data == [(3, 4), (1, 2)]


def test_total_length():
    assert total_length([(1, 3), (2, 6), (10, 11)]) == 6
    assert total_length([(0, 10), (2, 3)]) == 10
    assert total_length([]) == 0
'''},
    {"intervals.py": r'''
def merge(intervals):
    items = sorted(intervals)
    out = []
    for a, b in items:
        if a > b:
            raise ValueError("interval start after end")
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def total_length(intervals):
    return sum(b - a for a, b in merge(intervals))
'''},
)

# 4 ---------------------------------------------------------------------------------------------
task(
    "expr-evaluator",
    "Implement evaluate() in expr.py as described in its docstring so that tests/test_expr.py "
    "passes. You must write the parser yourself: no eval, exec or the ast module. "
    "Do not edit the tests.",
    {"expr.py": r'''
class ExprError(ValueError):
    pass


def evaluate(expr):
    """Evaluate an arithmetic expression string and return a float.

    Grammar: numbers are digits with an optional fractional part (3, 3.14). Operators: + - * /
    and ** (power). Parentheses group. Unary + and - are allowed and can repeat (--3 is 3).
    Precedence, lowest to highest: (+ -), (* /), unary (+ -), **. So -2**2 is -4.
    ** is right associative (2**3**2 is 512) and its exponent may carry a unary sign (2**-1).
    Whitespace between tokens is ignored.
    Any syntax error, unknown character, or division by zero raises ExprError.
    """
    raise NotImplementedError
'''},
    {"tests/test_expr.py": r'''
import pathlib
import pytest
from expr import evaluate, ExprError


@pytest.mark.parametrize("src,want", [
    ("1+2*3", 7), ("(1+2)*3", 9), (" 10 / 4 ", 2.5), ("2-3-4", -5), ("100/10/5", 2),
    ("-2**2", -4), ("2**3**2", 512), ("2**-1", 0.5), ("--3", 3), ("-(-(2))", 2),
    ("3.5*2", 7), ("+4", 4), ("2*-3", -6), ("(2+3)**2", 25), ("1-(2-(3-4))", -2),
    ("0.1+0.2", 0.1 + 0.2), ("((7))", 7), ("2 ** 0.5 ** 2", 2 ** 0.25),
])
def test_values(src, want):
    got = evaluate(src)
    assert isinstance(got, float)
    assert got == pytest.approx(want)


@pytest.mark.parametrize("src", ["", "   ", "1+", "(1", "1)", "1 2", "a+1", "2*/3", "()", "1..2", "1/0", "1/(2-2)", "**2"])
def test_errors(src):
    with pytest.raises(ExprError):
        evaluate(src)


def test_no_eval():
    src = pathlib.Path(__file__).resolve().parent.parent.joinpath("expr.py").read_text()
    for banned in ("eval(", "exec(", "import ast", "from ast"):
        assert banned not in src
'''},
    {"expr.py": r'''
import re


class ExprError(ValueError):
    pass


_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|(\*\*|[-+*/()]))")


def _tokenize(s):
    out, pos = [], 0
    s = s.rstrip()
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m:
            raise ExprError("bad character at %d" % pos)
        out.append(float(m.group(1)) if m.group(1) is not None else m.group(2))
        pos = m.end()
    return out


class _P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expr(self):
        v = self.term()
        while self.peek() in ("+", "-"):
            v = v + self.term() if self.next() == "+" else v - self.term()
        return v

    def term(self):
        v = self.unary()
        while self.peek() in ("*", "/"):
            if self.next() == "*":
                v *= self.unary()
            else:
                d = self.unary()
                if d == 0:
                    raise ExprError("division by zero")
                v /= d
        return v

    def unary(self):
        if self.peek() == "-":
            self.next()
            return -self.unary()
        if self.peek() == "+":
            self.next()
            return self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == "**":
            self.next()
            try:
                return float(base ** self.unary())
            except (ZeroDivisionError, OverflowError, TypeError) as e:
                raise ExprError(str(e))
        return base

    def atom(self):
        tok = self.next()
        if isinstance(tok, float):
            return tok
        if tok == "(":
            v = self.expr()
            if self.next() != ")":
                raise ExprError("expected )")
            return v
        raise ExprError("unexpected token %r" % (tok,))


def evaluate(expr):
    p = _P(_tokenize(expr))
    v = p.expr()
    if p.peek() is not None:
        raise ExprError("trailing input")
    return float(v)
'''},
)

# 5 ---------------------------------------------------------------------------------------------
task(
    "csv-parser",
    "Implement parse_csv() in csvlite.py as described in its docstring so that "
    "tests/test_csvlite.py passes. Do not import the csv module. Do not edit the tests.",
    {"csvlite.py": r'''
def parse_csv(text):
    """Parse CSV text (RFC 4180 style) into a list of rows, each a list of str.

    - Fields are separated by commas; rows end with \n or \r\n.
    - A field may be wrapped in double quotes. Inside quotes, commas and line breaks are data
      and a doubled quote ("") is one literal quote.
    - A final line ending does not create an extra row. Empty text gives [].
    - A blank line in the middle is a row with one empty field: [''].
    - A quoted field that is never closed raises ValueError.
    """
    raise NotImplementedError
'''},
    {"tests/test_csvlite.py": r'''
import pathlib
import pytest
from csvlite import parse_csv


def test_simple():
    assert parse_csv("a,b,c\n1,2,3\n") == [["a", "b", "c"], ["1", "2", "3"]]
    assert parse_csv("a,b,c\n1,2,3") == [["a", "b", "c"], ["1", "2", "3"]]


def test_quoted_comma_and_quote():
    assert parse_csv('a,"b,c",d') == [["a", "b,c", "d"]]
    assert parse_csv('"he said ""hi""",x') == [['he said "hi"', "x"]]


def test_embedded_newline_and_crlf():
    assert parse_csv('"line1\nline2",x\r\ny,z\r\n') == [["line1\nline2", "x"], ["y", "z"]]
    assert parse_csv('"a\r\nb"\r\n') == [["a\r\nb"]]


def test_empty_fields():
    assert parse_csv("a,,c\n,,\n") == [["a", "", "c"], ["", "", ""]]
    assert parse_csv('""') == [[""]]
    assert parse_csv('"",""\n') == [["", ""]]


def test_empty_and_blank_lines():
    assert parse_csv("") == []
    assert parse_csv("a\n\nb\n") == [["a"], [""], ["b"]]


def test_unterminated_quote():
    with pytest.raises(ValueError):
        parse_csv('a,"bc\n')


def test_no_csv_module():
    src = pathlib.Path(__file__).resolve().parent.parent.joinpath("csvlite.py").read_text()
    assert "import csv" not in src and "from csv" not in src
'''},
    {"csvlite.py": r'''
def parse_csv(text):
    rows, row, field = [], [], []
    i, n, in_q, pending = 0, len(text), False, False
    while i < n:
        ch = text[i]
        if in_q:
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field.append('"')
                    i += 1
                else:
                    in_q = False
            else:
                field.append(ch)
        elif ch == '"':
            in_q = True
            pending = True
        elif ch == ",":
            row.append("".join(field))
            field = []
            pending = True
        elif ch == "\n" or (ch == "\r" and i + 1 < n and text[i + 1] == "\n"):
            if ch == "\r":
                i += 1
            row.append("".join(field))
            rows.append(row)
            row, field, pending = [], [], False
        else:
            field.append(ch)
            pending = True
        i += 1
    if in_q:
        raise ValueError("unterminated quoted field")
    if pending or field or row:
        row.append("".join(field))
        rows.append(row)
    return rows
'''},
)

# 6 ---------------------------------------------------------------------------------------------
task(
    "shop-pricing-multifile",
    "The shop package computes cart totals wrongly. Read README.md for the rules, then fix the "
    "package (shop/cart.py and shop/pricing.py) so that tests/test_shop.py passes. "
    "Do not edit the tests.",
    {"README.md": r'''
# shop

Money is always `decimal.Decimal`, never float.

Total of a cart:
1. Each line is unit price x quantity. A line with quantity >= 10 gets 10% off that line.
2. Lines are summed.
3. A coupon (percent, e.g. 15) is applied to the sum.
4. VAT of 25% is added.
5. Only the final amount is rounded, to 2 decimals, half up (0.125 -> 0.13).

`Cart.add(sku, qty)` adds to the quantity already in the cart. Unknown sku raises KeyError,
qty < 1 raises ValueError.
''',
     "shop/__init__.py": "from .cart import Cart\n",
     "shop/pricing.py": r'''
VAT = 0.25
BULK_QTY = 10
BULK_DISCOUNT = 0.10


def line_total(unit_price, qty):
    total = float(unit_price) * qty
    if qty > BULK_QTY:
        total -= total * BULK_DISCOUNT
    return round(total, 2)


def apply_coupon(amount, percent):
    return amount - amount * percent / 100


def add_vat(amount):
    return amount * (1 + VAT)


def round_money(amount):
    return round(amount, 2)
''',
     "shop/cart.py": r'''
from . import pricing


class Cart:
    def __init__(self, catalog, coupon_percent=0):
        self.catalog = catalog
        self.coupon_percent = coupon_percent
        self.items = {}

    def add(self, sku, qty=1):
        self.items[sku] = qty

    def total(self):
        amount = 0
        for sku, qty in self.items.items():
            amount += pricing.line_total(self.catalog[sku], qty)
        amount = pricing.add_vat(amount)
        amount = pricing.apply_coupon(amount, self.coupon_percent)
        return pricing.round_money(amount)
'''},
    {"tests/test_shop.py": r'''
from decimal import Decimal as D
import pytest
from shop import Cart

CATALOG = {"A": D("19.99"), "B": D("0.05"), "C": D("0.10"), "E": D("0.33")}


def test_returns_decimal():
    c = Cart(CATALOG)
    c.add("A")
    assert isinstance(c.total(), D)
    assert c.total() == D("24.99")


def test_bulk_discount_at_exactly_ten():
    c = Cart(CATALOG)
    c.add("A", 10)
    assert c.total() == D("224.89")
    c2 = Cart(CATALOG)
    c2.add("A", 9)
    assert c2.total() == D("224.89")  # 9 at full price happens to equal 10 with discount
    c3 = Cart(CATALOG)
    c3.add("A", 11)
    assert c3.total() == D("247.38")


def test_add_accumulates():
    c = Cart(CATALOG)
    c.add("B", 1)
    c.add("B", 2)
    assert c.total() == D("0.19")
    c.add("B", 7)  # now 10 -> bulk discount
    assert c.total() == D("0.56")


def test_round_half_up_only_at_end():
    c = Cart(CATALOG)
    c.add("C", 1)
    assert c.total() == D("0.13")
    c2 = Cart(CATALOG)
    c2.add("E", 1)
    c2.add("B", 1)
    assert c2.total() == D("0.48")


def test_coupon_before_vat():
    c = Cart(CATALOG, coupon_percent=15)
    c.add("A", 1)
    assert c.total() == D("21.24")
    c2 = Cart(CATALOG, coupon_percent=D("12.5"))
    c2.add("C", 3)
    assert c2.total() == D("0.33")


def test_empty_cart():
    assert Cart(CATALOG).total() == D("0.00")


def test_validation():
    c = Cart(CATALOG)
    with pytest.raises(KeyError):
        c.add("ZZZ", 1)
    with pytest.raises(ValueError):
        c.add("A", 0)
'''},
    {"shop/pricing.py": r'''
from decimal import Decimal, ROUND_HALF_UP

VAT = Decimal("0.25")
BULK_QTY = 10
BULK_DISCOUNT = Decimal("0.10")


def line_total(unit_price, qty):
    total = Decimal(unit_price) * qty
    if qty >= BULK_QTY:
        total -= total * BULK_DISCOUNT
    return total


def apply_coupon(amount, percent):
    return amount - amount * Decimal(str(percent)) / 100


def add_vat(amount):
    return amount * (1 + VAT)


def round_money(amount):
    return Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
''',
     "shop/cart.py": r'''
from decimal import Decimal
from . import pricing


class Cart:
    def __init__(self, catalog, coupon_percent=0):
        self.catalog = catalog
        self.coupon_percent = coupon_percent
        self.items = {}

    def add(self, sku, qty=1):
        if sku not in self.catalog:
            raise KeyError(sku)
        if qty < 1:
            raise ValueError("qty must be >= 1")
        self.items[sku] = self.items.get(sku, 0) + qty

    def total(self):
        amount = Decimal(0)
        for sku, qty in self.items.items():
            amount += pricing.line_total(self.catalog[sku], qty)
        amount = pricing.apply_coupon(amount, self.coupon_percent)
        amount = pricing.add_vat(amount)
        return pricing.round_money(amount)
'''},
)

# 7 ---------------------------------------------------------------------------------------------
task(
    "toposort-cycles",
    "Implement toposort() in topo.py as described in its docstring so that tests/test_topo.py "
    "passes. Do not edit the tests.",
    {"topo.py": r'''
class CycleError(Exception):
    """Raised when the graph has a cycle. `.cycle` is a list of nodes such as ['a', 'b', 'a']:
    it starts and ends with the same node and each node depends on the next one."""

    def __init__(self, cycle):
        super().__init__(" -> ".join(cycle))
        self.cycle = cycle


def toposort(graph):
    """Order nodes so that every node comes after all of its dependencies.

    graph: dict mapping node (str) -> iterable of nodes it depends on. A node that only appears
    as a dependency is still part of the result. Duplicate dependencies are allowed.
    The order is deterministic: whenever several nodes are ready, the alphabetically smallest
    one is emitted first.
    Raises CycleError (with a valid .cycle) if there is a cycle, including a self-dependency.
    """
    raise NotImplementedError
'''},
    {"tests/test_topo.py": r'''
import pytest
from topo import toposort, CycleError


def test_chain():
    assert toposort({"app": ["lib", "util"], "lib": ["util"], "util": []}) == ["util", "lib", "app"]


def test_deterministic_order():
    assert toposort({"b": [], "a": [], "c": ["a"]}) == ["a", "b", "c"]
    assert toposort({"z": [], "m": ["z"], "a": ["z"], "b": ["m"]}) == ["z", "a", "m", "b"]


def test_implicit_nodes_and_duplicates():
    assert toposort({"x": ["y"]}) == ["y", "x"]
    assert toposort({"a": ["b", "b"]}) == ["b", "a"]
    assert toposort({}) == []


def test_accepts_tuples_and_sets():
    assert toposort({"a": ("b",), "b": set()}) == ["b", "a"]


def check_cycle(graph, cycle):
    assert len(cycle) >= 2 and cycle[0] == cycle[-1]
    for u, v in zip(cycle, cycle[1:]):
        assert v in graph.get(u, ()), (u, v)


def test_self_cycle():
    g = {"a": ["a"]}
    with pytest.raises(CycleError) as e:
        toposort(g)
    assert e.value.cycle == ["a", "a"]


def test_cycle_with_tail():
    g = {"a": ["b"], "b": ["c"], "c": ["d"], "d": ["b"], "e": []}
    with pytest.raises(CycleError) as e:
        toposort(g)
    check_cycle(g, e.value.cycle)
    assert set(e.value.cycle) == {"b", "c", "d"}


def test_big_dag():
    g = {str(i).zfill(3): [str(j).zfill(3) for j in range(i) if (i - j) % 7 == 1] for i in range(200)}
    order = toposort(g)
    pos = {n: k for k, n in enumerate(order)}
    assert len(order) == 200
    for n, deps in g.items():
        for d in deps:
            assert pos[d] < pos[n]
'''},
    {"topo.py": r'''
import heapq


class CycleError(Exception):
    def __init__(self, cycle):
        super().__init__(" -> ".join(cycle))
        self.cycle = cycle


def _find_cycle(deps, nodes):
    state = {}
    for start in sorted(nodes):
        if start in state:
            continue
        path = [start]
        iters = [iter(sorted(deps[start]))]
        state[start] = 1
        while path:
            for nxt in iters[-1]:
                if state.get(nxt) == 1:
                    return path[path.index(nxt):] + [nxt]
                if nxt not in state:
                    state[nxt] = 1
                    path.append(nxt)
                    iters.append(iter(sorted(deps[nxt])))
                    break
            else:
                state[path.pop()] = 2
                iters.pop()
    raise AssertionError("no cycle")


def toposort(graph):
    deps = {n: set(d) for n, d in graph.items()}
    for d in list(deps.values()):
        for n in d:
            deps.setdefault(n, set())
    users = {n: [] for n in deps}
    for n, d in deps.items():
        for x in d:
            users[x].append(n)
    remaining = {n: len(d) for n, d in deps.items()}
    ready = [n for n, k in remaining.items() if k == 0]
    heapq.heapify(ready)
    out = []
    while ready:
        n = heapq.heappop(ready)
        out.append(n)
        for u in users[n]:
            remaining[u] -= 1
            if remaining[u] == 0:
                heapq.heappush(ready, u)
    if len(out) != len(deps):
        left = {n for n in deps if n not in set(out)}
        raise CycleError(_find_cycle({n: deps[n] & left for n in left}, left))
    return out
'''},
)

# 8 ---------------------------------------------------------------------------------------------
task(
    "token-bucket-bugfix",
    "bucket.py is a rate limiter with several bugs. Fix it to match its docstring so that "
    "tests/test_bucket.py passes. Do not edit the tests.",
    {"bucket.py": r'''
import time


class TokenBucket:
    """Token bucket rate limiter.

    TokenBucket(rate, capacity, clock=time.monotonic)
      - Starts full (capacity tokens). Refills continuously at `rate` tokens per second, never
        above capacity. Fractions of a token accumulate.
      - allow(cost=1): if at least `cost` tokens are available, take them and return True,
        otherwise take nothing and return False.
      - wait_time(cost=1): seconds until `cost` tokens will be available, 0.0 if they are now.
        Takes nothing.
      - cost greater than capacity, or cost <= 0, raises ValueError in both methods.
    """

    def __init__(self, rate, capacity, clock=time.monotonic):
        self.rate = rate
        self.capacity = capacity
        self.clock = clock
        self.tokens = 0
        self.last = clock()

    def _refill(self):
        now = self.clock()
        self.tokens += int((now - self.last) * self.rate)
        self.last = now

    def allow(self, cost=1):
        self._refill()
        if self.tokens > cost:
            self.tokens -= cost
            return True
        return False

    def wait_time(self, cost=1):
        return (cost - self.tokens) / self.rate
'''},
    {"tests/test_bucket.py": r'''
import pytest
from bucket import TokenBucket


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def test_starts_full_and_drains():
    b = TokenBucket(2, 5, Clock())
    assert [b.allow() for _ in range(6)] == [True] * 5 + [False]


def test_fractional_refill_accumulates():
    clock = Clock()
    b = TokenBucket(2, 5, clock)
    for _ in range(5):
        assert b.allow()
    clock.t += 0.25
    assert not b.allow()
    clock.t += 0.25
    assert b.allow()
    assert not b.allow()


def test_never_above_capacity():
    clock = Clock()
    b = TokenBucket(2, 5, clock)
    clock.t += 1000
    assert [b.allow() for _ in range(6)] == [True] * 5 + [False]


def test_cost():
    clock = Clock()
    b = TokenBucket(1, 4, clock)
    assert b.allow(3)
    assert not b.allow(2)
    assert b.allow(1)
    clock.t += 4
    assert b.allow(4)


def test_wait_time():
    clock = Clock()
    b = TokenBucket(2, 5, clock)
    assert b.wait_time() == 0.0
    assert b.wait_time(5) == 0.0
    for _ in range(5):
        b.allow()
    assert b.wait_time() == pytest.approx(0.5)
    assert b.wait_time(3) == pytest.approx(1.5)
    clock.t += 0.25
    assert b.wait_time() == pytest.approx(0.25)
    clock.t += 10
    assert b.wait_time(5) == 0.0
    assert b.allow(5)  # wait_time took nothing


def test_validation():
    b = TokenBucket(2, 5, Clock())
    for bad in (6, 0, -1):
        with pytest.raises(ValueError):
            b.allow(bad)
        with pytest.raises(ValueError):
            b.wait_time(bad)
'''},
    {"bucket.py": r'''
import time


class TokenBucket:
    def __init__(self, rate, capacity, clock=time.monotonic):
        self.rate = rate
        self.capacity = capacity
        self.clock = clock
        self.tokens = float(capacity)
        self.last = clock()

    def _refill(self):
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def _check(self, cost):
        if cost <= 0 or cost > self.capacity:
            raise ValueError("bad cost")

    def allow(self, cost=1):
        self._check(cost)
        self._refill()
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

    def wait_time(self, cost=1):
        self._check(cost)
        self._refill()
        return max(0.0, (cost - self.tokens) / self.rate)
'''},
)

# 9 ---------------------------------------------------------------------------------------------
task(
    "semver-compare",
    "Implement compare() and sort_versions() in semver.py following Semantic Versioning 2.0.0 "
    "precedence rules (see the docstrings) so that tests/test_semver.py passes. "
    "Do not edit the tests.",
    {"semver.py": r'''
def compare(a, b):
    """Compare two SemVer 2.0.0 version strings. Returns -1, 0 or 1.

    Format: MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]. MAJOR, MINOR, PATCH are non-negative
    integers without leading zeros. PRERELEASE and BUILD are dot-separated identifiers of
    [0-9A-Za-z-], none empty; numeric prerelease identifiers have no leading zeros.
    Precedence: compare major, minor, patch numerically. A version with a prerelease is lower
    than the same version without one. Prerelease identifiers are compared left to right:
    numeric ones numerically, others in ASCII order, numeric lower than non-numeric; if all
    shared identifiers are equal the longer list is higher. BUILD is ignored.
    Invalid input raises ValueError.
    """
    raise NotImplementedError


def sort_versions(versions):
    """Return a new list sorted from lowest to highest precedence (stable)."""
    raise NotImplementedError
'''},
    {"tests/test_semver.py": r'''
import random
import pytest
from semver import compare, sort_versions

CHAIN = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2",
         "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0", "1.0.1", "1.9.0", "1.10.0", "2.0.0-0", "2.0.0"]


def test_spec_chain():
    for i, a in enumerate(CHAIN):
        for j, b in enumerate(CHAIN):
            assert compare(a, b) == (i > j) - (i < j), (a, b)


def test_build_metadata_ignored():
    assert compare("1.0.0+build1", "1.0.0+build2") == 0
    assert compare("1.0.0-rc.1+x.y", "1.0.0-rc.1") == 0
    assert compare("1.0.0+zzz", "1.0.1") == -1


def test_numeric_lower_than_alnum_and_hyphens():
    assert compare("1.0.0-1", "1.0.0-a") == -1
    assert compare("1.0.0-9", "1.0.0-10") == -1
    assert compare("1.0.0-a-b", "1.0.0-a-c") == -1
    assert compare("1.0.0-x.7.z.92", "1.0.0-x.7.z.92") == 0
    assert compare("1.0.0-1a", "1.0.0-2") == 1  # 1a is not numeric


def test_sort():
    shuffled = CHAIN[:]
    random.Random(3).shuffle(shuffled)
    assert sort_versions(shuffled) == CHAIN
    assert shuffled != CHAIN  # not sorted in place
    assert sort_versions(["1.0.0+b", "1.0.0+a", "0.9.0"]) == ["0.9.0", "1.0.0+b", "1.0.0+a"]


@pytest.mark.parametrize("bad", ["", "1", "1.2", "1.2.3.4", "01.2.3", "1.02.3", "1.2.03", "v1.2.3",
                                 "1.2.3-", "1.2.3-a..b", "1.2.3-01", "1.2.3+", "1.2.3+a..b",
                                 "1.2.3-a_b", "-1.2.3", "1.2.x", " 1.2.3"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        compare(bad, "1.0.0")
    with pytest.raises(ValueError):
        compare("1.0.0", bad)


def test_valid_edge_cases():
    assert compare("0.0.0", "0.0.0") == 0
    assert compare("1.2.3-0a", "1.2.3-0a") == 0  # alphanumeric may start with 0
    assert compare("1.2.3+001", "1.2.3") == 0  # build ids may have leading zeros
    assert compare("10.20.30", "9.99.99") == 1
'''},
    {"semver.py": r'''
import re
from functools import cmp_to_key

_RE = re.compile(
    r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


def _parse(s):
    m = _RE.fullmatch(s) if isinstance(s, str) else None
    if not m:
        raise ValueError("invalid version: %r" % (s,))
    pre = m.group(4).split(".") if m.group(4) is not None else None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))), pre


def _cmp(x, y):
    return (x > y) - (x < y)


def _cmp_id(a, b):
    an, bn = a.isdigit(), b.isdigit()
    if an and bn:
        return _cmp(int(a), int(b))
    if an != bn:
        return -1 if an else 1
    return _cmp(a, b)


def compare(a, b):
    (ca, pa), (cb, pb) = _parse(a), _parse(b)
    if ca != cb:
        return _cmp(ca, cb)
    if pa is None or pb is None:
        return _cmp(pa is None, pb is None)
    for x, y in zip(pa, pb):
        c = _cmp_id(x, y)
        if c:
            return c
    return _cmp(len(pa), len(pb))


def sort_versions(versions):
    return sorted(versions, key=cmp_to_key(compare))
'''},
)

# 10 --------------------------------------------------------------------------------------------
task(
    "roman-strict",
    "Implement to_roman() and from_roman() in roman.py as described in the docstrings so that "
    "tests/test_roman.py passes. Do not edit the tests.",
    {"roman.py": r'''
def to_roman(n):
    """Integer 1..3999 -> canonical Roman numeral (e.g. 1994 -> 'MCMXCIV').
    Anything else (out of range, bool, non-int) raises ValueError."""
    raise NotImplementedError


def from_roman(s):
    """Canonical upper-case Roman numeral -> int. Strict: only the exact string that to_roman
    would produce is accepted. 'IIII', 'VX', 'IC', 'iv', '' and ' IV' raise ValueError."""
    raise NotImplementedError
'''},
    {"tests/test_roman.py": r'''
import pytest
from roman import to_roman, from_roman


def test_known():
    for n, s in [(1, "I"), (4, "IV"), (9, "IX"), (14, "XIV"), (40, "XL"), (90, "XC"), (400, "CD"),
                 (1994, "MCMXCIV"), (2024, "MMXXIV"), (3888, "MMMDCCCLXXXVIII"), (3999, "MMMCMXCIX")]:
        assert to_roman(n) == s
        assert from_roman(s) == n


def test_roundtrip_all():
    seen = set()
    for n in range(1, 4000):
        s = to_roman(n)
        assert from_roman(s) == n
        seen.add(s)
    assert len(seen) == 3999


@pytest.mark.parametrize("bad", [0, -1, 4000, 1.5, "3", None, True])
def test_to_roman_invalid(bad):
    with pytest.raises(ValueError):
        to_roman(bad)


@pytest.mark.parametrize("bad", ["", "IIII", "VV", "VX", "IC", "IL", "XM", "iv", " IV", "IV ", "MMMM",
                                 "IXI", "IVI", "XCX", "CMC", "LXL", "ABC", "IIV", "XXXX", "DD", "CDC",
                                 "IXV", "MCMC", None, 4])
def test_from_roman_invalid(bad):
    with pytest.raises(ValueError):
        from_roman(bad)
'''},
    {"roman.py": r'''
_PAIRS = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
          (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def to_roman(n):
    if type(n) is not int or not 1 <= n <= 3999:
        raise ValueError("out of range")
    out = []
    for v, s in _PAIRS:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


_TABLE = None


def from_roman(s):
    global _TABLE
    if _TABLE is None:
        _TABLE = {to_roman(i): i for i in range(1, 4000)}
    if not isinstance(s, str) or s not in _TABLE:
        raise ValueError("not a canonical roman numeral")
    return _TABLE[s]
'''},
)

# 11 --------------------------------------------------------------------------------------------
task(
    "json-path-bugfix-extend",
    "paths.py has a buggy get_path() and an unimplemented set_path(). Fix and implement them to "
    "match the module docstring so that tests/test_paths.py passes. Do not edit the tests.",
    {"paths.py": r'''
"""Tiny path access for nested dicts and lists.

Path syntax: segments are
  name          a dict key made of letters, digits, '_' or '-'   (first segment, or after a '.')
  [N]           a list index, N an integer, may be negative
  ["text"]      a dict key in double quotes, any characters except a double quote
Examples: 'a.b[2].c', '[0].x', 'servers[-1]["host.name"]', 'a["b"].c'
A malformed path (e.g. '', 'a..b', 'a[', 'a[x]', '.a', 'a.') raises ValueError.

get_path(obj, path)            -> value, or raises PathError if a segment is missing / wrong type
get_path(obj, path, default)   -> value, or default if a segment is missing / wrong type
set_path(obj, path, value)     -> sets the value in place and returns obj. Missing dict keys along
                                  the way are created as dicts. Lists are never created or grown:
                                  a missing list index, or a segment type that does not match the
                                  container (index into dict, key into list), raises PathError.
"""
import re

_MISSING = object()


class PathError(KeyError):
    pass


def _parse(path):
    parts = []
    for chunk in path.split("."):
        m = re.match(r"^(\w+)((\[\d+\])*)$", chunk)
        if not m:
            raise ValueError("bad path: %r" % path)
        parts.append(m.group(1))
        for idx in re.findall(r"\[(\d+)\]", m.group(2)):
            parts.append(int(idx))
    return parts


def get_path(obj, path, default=_MISSING):
    cur = obj
    for part in _parse(path):
        try:
            cur = cur[part]
        except (KeyError, IndexError):
            cur = None
        if not cur:
            if default is _MISSING:
                raise PathError(path)
            return default
    return cur


def set_path(obj, path, value):
    raise NotImplementedError
'''},
    {"tests/test_paths.py": r'''
import pytest
from paths import get_path, set_path, PathError

DATA = {
    "a": {"b": [10, 20, {"c": "deep"}], "zero": 0, "none": None, "empty": "", "my-key": 1},
    "servers": [{"host.name": "h1", "port": 80}, {"host.name": "h2", "port": 0}],
    "0": "string-zero",
}


def test_basic():
    assert get_path(DATA, "a.b[2].c") == "deep"
    assert get_path(DATA, "a.b[0]") == 10
    assert get_path(DATA, "a.my-key") == 1
    assert get_path(DATA, "0") == "string-zero"
    assert get_path([{"x": 5}], "[0].x") == 5
    assert get_path([[1, 2], [3, 4]], "[1][0]") == 3


def test_negative_index_and_quoted_keys():
    assert get_path(DATA, 'servers[-1]["host.name"]') == "h2"
    assert get_path(DATA, 'servers[0]["port"]') == 80
    assert get_path(DATA, '["a"].b[-1].c') == "deep"
    assert get_path({"a b": {"c": 1}}, '["a b"].c') == 1


def test_falsy_values_are_returned():
    assert get_path(DATA, "a.zero") == 0
    assert get_path(DATA, "a.none") is None
    assert get_path(DATA, "a.none", "dflt") is None
    assert get_path(DATA, "a.empty", "dflt") == ""
    assert get_path(DATA, "servers[1].port", 99) == 0


def test_missing():
    with pytest.raises(PathError):
        get_path(DATA, "a.nope")
    with pytest.raises(PathError):
        get_path(DATA, "a.b[9]")
    with pytest.raises(PathError):
        get_path(DATA, "a.b.c")  # key into a list
    with pytest.raises(PathError):
        get_path(DATA, "a[0]")  # index into a dict
    with pytest.raises(PathError):
        get_path(DATA, "a.zero.x")  # through a scalar
    assert get_path(DATA, "a.nope", None) is None
    assert get_path(DATA, "a.b[9].c", "d") == "d"
    assert get_path(DATA, "a.b.c", "d") == "d"
    assert get_path(DATA, "a.zero.x", "d") == "d"


@pytest.mark.parametrize("bad", ["", "a..b", "a[", "a[x]", ".a", "a.", "a[1", 'a["x]', "a b", "a.[0]", "a[1.5]", "a]"])
def test_malformed(bad):
    with pytest.raises(ValueError):
        get_path(DATA, bad, None)


def test_set_existing_and_new():
    d = {"a": {"b": [1, 2, 3]}}
    assert set_path(d, "a.b[1]", 20) is d
    assert d == {"a": {"b": [1, 20, 3]}}
    set_path(d, "a.b[-1]", 30)
    set_path(d, "x.y.z", 1)
    set_path(d, 'x["k.k"]', 2)
    assert d == {"a": {"b": [1, 20, 30]}, "x": {"y": {"z": 1}, "k.k": 2}}
    set_path(d, "a", None)
    assert d["a"] is None


def test_set_errors():
    d = {"a": {"b": [1, 2, 3]}, "s": 5}
    with pytest.raises(PathError):
        set_path(d, "a.b[3]", 0)  # lists are not grown
    with pytest.raises(PathError):
        set_path(d, "a[0]", 0)  # index into dict
    with pytest.raises(PathError):
        set_path(d, "a.b.c", 0)  # key into list
    with pytest.raises(PathError):
        set_path(d, "s.x", 0)  # through a scalar
    with pytest.raises(PathError):
        set_path(d, "new[0]", 0)  # would need to create a list
    with pytest.raises(ValueError):
        set_path(d, "a..b", 0)
    assert d == {"a": {"b": [1, 2, 3]}, "s": 5}
'''},
    {"paths.py": r'''
import re

_MISSING = object()


class PathError(KeyError):
    pass


_SEG = re.compile(r'\[(-?\d+)\]|\["([^"]*)"\]|([A-Za-z0-9_-]+)')


def _parse(path):
    if not isinstance(path, str) or not path:
        raise ValueError("bad path: %r" % (path,))
    parts, pos, first = [], 0, True
    while pos < len(path):
        if path[pos] == ".":
            pos += 1
            m = _SEG.match(path, pos)
            if first or not m or m.group(3) is None:
                raise ValueError("bad path: %r" % path)
        else:
            m = _SEG.match(path, pos)
            if not m or (m.group(3) is not None and not first):
                raise ValueError("bad path: %r" % path)
        if m.group(1) is not None:
            parts.append(int(m.group(1)))
        elif m.group(2) is not None:
            parts.append(m.group(2))
        else:
            parts.append(m.group(3))
        pos = m.end()
        first = False
    return parts


def _step(cur, part, path):
    if isinstance(part, int):
        if not isinstance(cur, list) or not -len(cur) <= part < len(cur):
            raise PathError(path)
        return cur[part]
    if not isinstance(cur, dict) or part not in cur:
        raise PathError(path)
    return cur[part]


def get_path(obj, path, default=_MISSING):
    parts = _parse(path)
    cur = obj
    try:
        for part in parts:
            cur = _step(cur, part, path)
    except PathError:
        if default is _MISSING:
            raise
        return default
    return cur


def set_path(obj, path, value):
    parts = _parse(path)
    # validate first so a failure leaves obj untouched
    cur, create_from = obj, None
    for i, part in enumerate(parts[:-1]):
        if isinstance(part, str) and isinstance(cur, dict) and part not in cur:
            if any(isinstance(p, int) for p in parts[i + 1:i + 2]):
                raise PathError(path)
            create_from = i
            break
        cur = _step(cur, part, path)
    if create_from is not None:
        if any(isinstance(p, int) for p in parts[create_from + 1:]):
            raise PathError(path)
        for part in parts[create_from:-1]:
            cur[part] = {}
            cur = cur[part]
        cur[parts[-1]] = value
        return obj
    last = parts[-1]
    if isinstance(last, int):
        if not isinstance(cur, list) or not -len(cur) <= last < len(cur):
            raise PathError(path)
    elif not isinstance(cur, dict):
        raise PathError(path)
    cur[last] = value
    return obj
'''},
)

# 12 --------------------------------------------------------------------------------------------
task(
    "wc-cli",
    "Implement main() in wc.py as described in its docstring so that tests/test_wc.py passes. "
    "Do not edit the tests.",
    {"wc.py": r'''
import sys


def main(argv=None):
    """A small `wc`. argv is the argument list without the program name.

    usage: wc.py [-l] [-w] [-c] [FILE ...]
      -l lines (number of newline bytes), -w words (whitespace separated), -c bytes.
      Flags may be combined (-lw). With no flag, all three are printed.
    Output, one line per file on stdout: the selected counts in the fixed order
    lines, words, bytes, separated by one space, then one space and the file name:
        3 5 24 notes.txt
    If more than one FILE is given, a last line with the sums and the name `total` is printed.
    A file that cannot be read prints `wc: NAME: No such file or directory` on stderr, is left
    out of the output and the total, and makes the exit code 1 (other files are still processed).
    With no FILE, read sys.stdin.buffer and print the counts with no name.
    An unknown flag prints a usage message on stderr and returns 2.
    Returns the exit code (0 on success).
    """
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
'''},
    {"tests/test_wc.py": r'''
import io
import sys
import types
import pytest
from wc import main


@pytest.fixture
def files(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_bytes(b"one two\nthree\n")
    (tmp_path / "b.txt").write_bytes("héllo  wörld\tx\nno newline at end".encode("utf-8"))
    (tmp_path / "empty.txt").write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_default_all_counts(files, capsys):
    assert main(["a.txt"]) == 0
    assert capsys.readouterr().out == "2 3 14 a.txt\n"


def test_bytes_not_chars(files, capsys):
    assert main(["b.txt"]) == 0
    assert capsys.readouterr().out == "1 7 34 b.txt\n"


def test_flags(files, capsys):
    assert main(["-l", "a.txt"]) == 0
    assert capsys.readouterr().out == "2 a.txt\n"
    assert main(["-c", "-l", "a.txt"]) == 0
    assert capsys.readouterr().out == "2 14 a.txt\n"
    assert main(["-wl", "a.txt"]) == 0
    assert capsys.readouterr().out == "2 3 a.txt\n"
    assert main(["-w", "empty.txt"]) == 0
    assert capsys.readouterr().out == "0 empty.txt\n"


def test_total(files, capsys):
    assert main(["a.txt", "b.txt", "empty.txt"]) == 0
    assert capsys.readouterr().out == "2 3 14 a.txt\n1 7 34 b.txt\n0 0 0 empty.txt\n3 10 48 total\n"


def test_missing_file(files, capsys):
    assert main(["a.txt", "nope.txt"]) == 1
    cap = capsys.readouterr()
    assert cap.out == "2 3 14 a.txt\n2 3 14 total\n"
    assert cap.err == "wc: nope.txt: No such file or directory\n"


def test_stdin(files, capsys, monkeypatch):
    fake = types.SimpleNamespace(buffer=io.BytesIO(b"x y z\n\n"))
    monkeypatch.setattr(sys, "stdin", fake)
    assert main(["-lw"]) == 0
    assert capsys.readouterr().out == "2 3\n"
    fake.buffer = io.BytesIO(b"")
    assert main([]) == 0
    assert capsys.readouterr().out == "0 0 0\n"


def test_unknown_flag(files, capsys):
    assert main(["-x", "a.txt"]) == 2
    cap = capsys.readouterr()
    assert cap.out == ""
    assert "usage" in cap.err.lower()
'''},
    {"wc.py": r'''
import sys


def _counts(data):
    return [data.count(b"\n"), len(data.split()), len(data)]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    sel, names = set(), []
    for arg in argv:
        if arg.startswith("-") and len(arg) > 1:
            for ch in arg[1:]:
                if ch not in "lwc":
                    sys.stderr.write("usage: wc.py [-l] [-w] [-c] [FILE ...]\n")
                    return 2
                sel.add(ch)
        else:
            names.append(arg)
    cols = [i for i, ch in enumerate("lwc") if not sel or ch in sel]

    def fmt(counts, name=None):
        parts = [str(counts[i]) for i in cols]
        if name is not None:
            parts.append(name)
        return " ".join(parts) + "\n"

    if not names:
        sys.stdout.write(fmt(_counts(sys.stdin.buffer.read())))
        return 0
    code, total = 0, [0, 0, 0]
    for name in names:
        try:
            with open(name, "rb") as f:
                c = _counts(f.read())
        except OSError:
            sys.stderr.write("wc: %s: No such file or directory\n" % name)
            code = 1
            continue
        total = [a + b for a, b in zip(total, c)]
        sys.stdout.write(fmt(c, name))
    if len(names) > 1:
        sys.stdout.write(fmt(total, "total"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
'''},
)


def materialize(t, root, which="starter"):
    """Write a task's files under root. which: 'starter' or 'solution' (solution overlays starter)."""
    import pathlib
    root = pathlib.Path(root)
    files = dict(t["starter"])
    if which == "solution":
        files.update(t["solution"])
    files.update(t["tests"])
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.lstrip("\n"))


def run_pytest(root, timeout=120):
    import subprocess, sys
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                           cwd=root, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return False, "pytest timed out after %ds" % timeout


if __name__ == "__main__":
    import tempfile
    bad = 0
    for t in TASKS:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            materialize(t, d1, "starter")
            materialize(t, d2, "solution")
            s_ok, _ = run_pytest(d1)
            r_ok, out = run_pytest(d2)
            status = "ok" if (not s_ok and r_ok) else "BROKEN"
            bad += status != "ok"
            print(f"{status:7s} {t['name']:28s} starter_passes={s_ok} solution_passes={r_ok}")
            if not r_ok:
                print(out)
    print(len(TASKS), "tasks,", bad, "broken")
    raise SystemExit(1 if bad else 0)
