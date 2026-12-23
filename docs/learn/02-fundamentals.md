# 02 — Language fundamentals

**Goal:** variables, types, operators, strings, conditionals, loops and
functions — the vocabulary every later module uses.

## Variables

```xvn
let score = 10;      // changeable
score += 5;          // compound assignment: score is now 15
const RR_MIN = 8;    // fixed — reassigning a const is an error
print("score {score}, min RR 1:{RR_MIN}");
```

`let` for values that change, `const` for values that must not. Optional
type annotations exist (`let x: int = 5;`) and are checked at runtime;
you can ignore them until module 07.

## Types

```xvn
print(type(5));        // number
print(type(3.14));     // number
print(type("xvn"));    // string
print(type(true));     // bool
print(type(null));     // null — the absence of a value
print(type([1, 2]));   // list   (module 03)
print(type({a: 1}));   // map    (module 03)
```

Truthiness: `null`, `false`, `0` and `""` are false; everything else is
true. Convert explicitly with `int(...)`, `float(...)`, `str(...)`,
`bool(...)` — never guess what a value "probably" is.

## Operators

```xvn
print(7 + 3);    // 10    arithmetic: + - * / % **
print(7 > 3);    // true  comparison: == != < <= > >=
print(true and false);   // false   logic: and / or / not (also && || !)
let label = score >= 50 ? "pass" : "retry";   // ternary
```

## Strings

```xvn
let s = "  Witness is the voice  ";
print(s.trim());                 // strip surrounding space
print(s.trim().upper());         // WITNESS IS THE VOICE
print("a,b,c".split(","));       // [a, b, c]
print("hello".length());         // 5
print("xvn".contains("v"));      // true
print("{40 + 2}");               // interpolation evaluates any expression
```

Methods chain: each returns a new string you can call the next method on.

## Conditionals

```xvn
if (score >= 70) { print("A"); }
elif (score >= 50) { print("pass"); }
else { print("retry"); }
```

Blocks use `{ }`. There is no indentation rule — but format like there
is (`xvn fmt file.xvn` does it for you).

## Loops

```xvn
for i in range(5) { print(i); }          // 0 1 2 3 4
for i in range(1, 4) { print(i); }       // 1 2 3
let n = 3;
while (n > 0) { print(n); n -= 1; }      // 3 2 1
for i in range(10) {
  if (i == 3) { continue; }              // skip this round
  if (i == 6) { break; }                 // stop entirely
  print(i);
}
```

## Functions

```xvn
fn square(x) { return x * x; }
print(square(9));                        // 81

fn fib(n) {                              // recursion
  if (n < 2) { return n; }
  return fib(n - 1) + fib(n - 2);
}
print(fib(10));                          // 55

let double = fn(x) { return x * 2; };    // anonymous, first-class
print(double(21));                       // 42
```

A function with no `return` returns `null`. Functions are values: store
them, pass them, return them (that becomes closures in module 03).

## Checkpoint

```bash
xvn examples/learn/02-fundamentals.xvn
```

```
82 -> A
47 -> retry
65 -> pass
average 64.66666666666667 (number)
WITNESS
```

Rebuild it from memory, then change the grade boundaries.

## Exercises

1. FizzBuzz 1–15: multiples of 3 print `Fizz`, of 5 `Buzz`, of both
   `FizzBuzz`, else the number. (Reference: `examples/fizzbuzz.xvn`.)
2. Write `fn is_even(n)` and print the even numbers from 1 to 10.
3. Given `let raw = "  blxkhearted xvn ";`, print it trimmed and upper.
4. Write `fn greet(name, city)` returning `"Hello {name} from {city}"`
   and print it for yourself.

<details><summary>Solutions</summary>

1. Loop `range(1, 16)`, test `i % 15 == 0` first, then `% 3`, then `% 5`.
2. `fn is_even(n) { return n % 2 == 0; }` then
   `for i in range(1, 11) { if (is_even(i)) { print(i); } }`
3. `print(raw.trim().upper());` → `BLXKHEARTED XVN`
4. `fn greet(name, city) { return "Hello {name} from {city}"; }`

</details>

Next: [03 — Intermediate programming](03-intermediate.md)
