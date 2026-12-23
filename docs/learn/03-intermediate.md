# 03 — Intermediate programming

**Goal:** collections, error handling, classes, closures and pattern
matching — where programs stop being scripts and start being systems.

## Collections: lists and maps

```xvn
let xs = [3, 1, 2];
xs.push(4);
print(xs.sort());                              // [1, 2, 3, 4]
print(xs.map(fn(x) { return x * 10; }));       // transform each
print(xs.filter(fn(x) { return x > 2; }));     // keep some
print(xs.reduce(fn(a, b) { return a + b; }, 0));  // fold to one value
print(len(xs)); print(xs[0]);                  // length, index from 0

let trade = {pair: "XAUUSD", rr: 12};          // map: named fields
print(trade.pair);                             // dot access
trade.rr = 15;
print(trade.keys());                           // [pair, rr]
print(trade.get("missing", "n/a"));            // safe access with default
```

Lists of maps are the shape of real data:

```xvn
let trades = [{pair: "XAUUSD", rr: 12}, {pair: "GER40", rr: 4}];
let strong = trades.filter(fn(t) { return t.rr >= 8; });
print(len(strong));                            // 1
```

Pipes read left-to-right: `value |> fn` means `fn(value)`.

```xvn
print([1, 2, 3] |> sum);                       // 6
```

## Error handling

Fail loudly and catch deliberately:

```xvn
try {
  throw Error("no storyline, no trade");
} catch (e) {
  print("caught: {e.message}");
}
```

`throw` raises; `try/catch` handles. Throw `Error("...")` with a message
a human can act on. Catch only what you can actually handle — swallowing
errors silently is how bugs become mysteries. Module 05 uses this for
input validation; module 06 for network failures.

## Classes

```xvn
class Animal {
  init(name) { this.name = name; }             // constructor
  speak() { return this.name + " makes a sound"; }
}
class Dog extends Animal {                     // inheritance
  speak() { return super.speak() + " — woof"; }
}
print(Dog("Rex").speak());                     // Rex makes a sound — woof
```

`this` is the current object; `super.method()` calls the parent version.
Classes bundle state (`this.balance`) with the operations allowed on it —
that is how you enforce rules like "never overdraw" in one place.

## Closures

A function remembers the variables where it was created:

```xvn
fn make_counter(start) {
  let n = start;
  return fn() { n += 1; return n; };           // n lives on inside
}
let next = make_counter(10);
print(next()); print(next());                  // 11, 12
```

Each call to `make_counter` makes a fresh, private `n`. Closures are how
you build factories, callbacks and small state machines without classes.

## Pattern matching

`match` branches on a value and binds names:

```xvn
let label = match score {
  100 => "perfect",
  0 => "zero",
  n => "scored {n}"        // catch-all binding
};
```

Use `match` when you are classifying one value; use `if/elif` when each
branch tests a different condition.

## Checkpoint

```bash
xvn examples/learn/03-intermediate.xvn
```

```
counter 11 12
caught: insufficient funds
balance 150
strong trades: 1
XAUUSD: elite
GER40: rr 4
```

It combines all five topics: an `Account` class that throws on overdraw,
a closure counter, list filtering and `match`.

## Exercises

1. Sum of squares of `[1, 2, 3, 4]` using `map` + `reduce`. (→ 30)
2. `fn make_multiplier(k)` returning a function that multiplies by `k`.
   Prove two multipliers don't share state.
3. Extend the checkpoint `Account` with a `statement()` method printing
   owner and balance.
4. Use `match` to label an HTTP status: 200 → `"ok"`, 404 → `"missing"`,
   anything else → `"status {n}"`.

<details><summary>Solutions</summary>

1. `print([1,2,3,4].map(fn(x){return x*x;}).reduce(fn(a,b){return a+b;}, 0));`
2. `fn make_multiplier(k) { return fn(x) { return x * k; }; }`
3. Inside the class: `statement() { print("{this.owner}: {this.balance}"); }`
4. `let label = match status { 200 => "ok", 404 => "missing", n => "status {n}" };`

</details>

Next: [04 — Modular programming](04-modular-programming.md)
