# Xvn in 15–20 minutes (for Python developers)

Goal: by the end you have written and run a **useful program** — an expense
report CLI — not just printed "hello". No migration pitch. If Xvn earns a
second look, it will be because this felt good.

Two routes, same code:

- **No install (2 min faster):** open the playground —
  <https://xvn-showcase.vercel.app> (or the full editor,
  <https://xvn-studio.vercel.app>) — and paste each step in.
- **Local:** install once, then `xvn run report.xvn`.
  See [INSTALL.md](INSTALL.md); `xvn doctor` verifies the install.
  From a clone: `python3 -m xvn_lang run report.xvn`.

> Status honesty, up front: Xvn is young. What is specified, what is
> implemented, and what is experimental are kept separate in
> [STATUS.md](STATUS.md). Everything in this tutorial is implemented and
> tested on both the reference interpreter and the browser subset.

## Minute 0–3 — first program

Python:

```python
name = "Ada"
print(f"Hello, {name}!")
```

Xvn (`hello.xvn`):

```xvn
let name = "Ada";
print("Hello, {name}!");
```

Differences to notice: `let` declares, `;` ends statements, `{}` blocks
instead of indentation, interpolation is `"{name}"` (no `f` prefix).
Run it: `xvn run hello.xvn` → `Hello, Ada!`

## Minute 3–7 — data and functions

```xvn
let expenses = [
  {item: "data", amount: 3500, kind: "work"},
  {item: "transport", amount: 2000, kind: "life"},
  {item: "studio time", amount: 15000, kind: "work"}
];

fn total(rows) {
  let sum = 0;
  for row in rows { sum += row.amount; }
  return sum;
}

print("total: NGN {total(expenses)}");
```

Maps use `{item: "data"}` (bare keys, dot access `row.amount` — like a
Python dict plus `SimpleNamespace`). Lists, `for x in list`, and functions
work the way you expect. `const` is `let` that cannot be reassigned.

## Minute 7–11 — filter, ternary, match

```xvn
let work = expenses.filter(fn(e) { return e.kind == "work"; });
print("work: NGN {total(work)} ({len(work)} items)");

for e in expenses {
  let flag = e.amount >= 10000 ? "  <- big one" : "";
  print("- {e.item}: NGN {e.amount}{flag}");
}

let label = match len(work) { 0 => "none", 1 => "one", n => "{n} items" };
print(label);
```

Anonymous functions are `fn(e) { ... }` (Python's `lambda`, but multi-line
and with real closures). `match` is pattern matching with a catch-all
binding (`n =>`). The pipe operator chains: `expenses |> total` means
`total(expenses)`.

## Minute 11–15 — make it a real CLI (local route)

Add arguments and validation. This is the full program —
[`examples/showcase/expense-report.xvn`](../examples/showcase/expense-report.xvn)
is the data-only version; save this as `report.xvn`:

```xvn
import sys;

let expenses = [
  {item: "data", amount: 3500, kind: "work"},
  {item: "transport", amount: 2000, kind: "life"},
  {item: "studio time", amount: 15000, kind: "work"},
  {item: "food", amount: 4500, kind: "life"}
];

fn total(rows) {
  let sum = 0;
  for row in rows { sum += row.amount; }
  return sum;
}

let args = sys.argv();
let kind = len(args) > 0 ? args[0] : "all";
if (kind != "all" && kind != "work" && kind != "life") {
  print("usage: xvn run report.xvn [all|work|life]");
  sys.exit(2);
}
let rows = kind == "all" ? expenses
  : expenses.filter(fn(e) { return e.kind == kind; });
print("{kind}: NGN {total(rows)} across {len(rows)} item(s)");
```

```bash
xvn run report.xvn          # all: NGN 25000 across 4 item(s)
xvn run report.xvn work     # work: NGN 18500 across 2 item(s)
xvn run report.xvn bogus    # usage + exit code 2
```

Errors are values you can catch: `try { throw Error("boom"); } catch (e) {
print(e.message); }`. Classes look like
[`examples/showcase/grade-book.xvn`](../examples/showcase/grade-book.xvn).

## Minute 15–20 — modules, and where to go next

Split code across files and import it — programs reuse other `.xvn` files:

```xvn
// money.xvn
fn ngn(amount) { return "NGN {amount}"; }
```

```xvn
// main.xvn
import "money.xvn" as money;
print(money.ngn(25000));
```

Runnable version: [`examples/learn/04-modules/`](../examples/learn/04-modules/).
Then pick a path:

| Next step | Where |
|---|---|
| Full curriculum (01–07, build-things style) | [CURRICULUM.md](CURRICULUM.md) |
| Runnable projects to steal from | [../examples/README.md](../examples/README.md) |
| Security tools written in Xvn (authorized labs) | README "dogfooding" section |
| Language reference | [SPEC.md](SPEC.md) |
| What is spec vs implemented vs experimental | [STATUS.md](STATUS.md) |
| Editor extension | <https://open-vsx.org/extension/xanforge/xvn-studio> |

## Python → Xvn cheat sheet

| Python | Xvn |
|---|---|
| `x = 5` | `let x = 5;` (`const` = frozen) |
| `f"hi {name}"` | `"hi {name}"` |
| `def f(a): return a + 1` | `fn f(a) { return a + 1; }` |
| `lambda e: e.kind` | `fn(e) { return e.kind; }` |
| `{"item": "data"}` / `d["item"]` | `{item: "data"}` / `d.item` |
| `if/elif/else:` + indent | `if (...) { } elif (...) { } else { }` |
| `for x in xs:` | `for x in xs { }` |
| `try/except` | `try { } catch (e) { }` (`except` alias works) |
| `class Dog(Animal):` + `self` | `class Dog extends Animal { }` + `this` (`self` alias) |
| `import json` | `import json;` (also `net crypto sqlite regex csv …`) |
| `sys.argv[1:]` | `import sys; sys.argv()` |
| `None / True / False` | `null / true / false` |

One honest warning: plain `xvn file.xvn` runs with your full privileges,
like Python. For untrusted code use `xvn run --sandbox` / `--isolated` —
see [../SECURITY.md](../SECURITY.md).
