# Xvn examples — runnable learning projects

Every file here runs. From the repo root:

```bash
xvn run examples/hello.xvn          # installed CLI
python3 -m xvn_lang run examples/hello.xvn   # from source, no install
```

No install at all: paste the showcase examples into the playground —
<https://xvn-showcase.vercel.app> — they are verified to produce identical
output in the browser subset and the reference interpreter.
New here? Start with [docs/START-HERE-15-MINUTES.md](../docs/START-HERE-15-MINUTES.md).

## Showcase (playground-safe, build-things first)

| Project | Teaches | Expected output (first line) |
|---|---|---|
| [showcase/expense-report.xvn](showcase/expense-report.xvn) | maps, `filter`, closures, ternary | `total spent: NGN 25000` |
| [showcase/text-stats.xvn](showcase/text-stats.xvn) | strings, `split`, maps, `match` | `8 words, 4 unique` |
| [showcase/grade-book.xvn](showcase/grade-book.xvn) | classes, `throw/catch`, validation | `rejected: score out of range: 140` |

## Learn (curriculum checkpoints 01–07)

| File | Module |
|---|---|
| [learn/01-hello.xvn](learn/01-hello.xvn) | Meet Xvn: first program |
| [learn/02-fundamentals.xvn](learn/02-fundamentals.xvn) | Variables, types, operators, loops, functions |
| [learn/03-intermediate.xvn](learn/03-intermediate.xvn) | Collections, errors, classes, closures, `match` |
| [learn/04-modules/main.xvn](learn/04-modules/main.xvn) | `.xvn` modules: import and reuse |
| [learn/05-report-cli.xvn](learn/05-report-cli.xvn) | Real CLI: args, validation, HTTP, reporting (`xvn run … Ada 82`) |
| [learn/06-security-lab.xvn](learn/06-security-lab.xvn) | Security tools on your own lab (offline JWT by default) |
| [learn/07-vm-transpile.xvn](learn/07-vm-transpile.xvn) | One program, three engines: interpreter / VM / C |

Full lessons: [docs/CURRICULUM.md](../docs/CURRICULUM.md).

## Classics

| File | Shows |
|---|---|
| [hello.xvn](hello.xvn) | Interpolation + loop |
| [fib.xvn](fib.xvn) | Recursion |
| [fizzbuzz.xvn](fizzbuzz.xvn) | Conditionals |
| [classes.xvn](classes.xvn) | Inheritance, `super` |
| [todo.xvn](todo.xvn) | Lists of maps |
| [sev_calculator.xvn](sev_calculator.xvn) | Trading RR calculator (domain logic) |
| [memecoin_ladder.xvn](memecoin_ladder.xvn) | Sell-ladder maths (domain logic) |

## Security assessment tools (authorized targets only)

[pentest/](pentest/) — port scan, header audit, web audit, directory
discovery, hash ID/crack, JWT audit, secrets scan. Active tools refuse to
run without `--authorized`: your lab, or written permission, only.
These demonstrate what can be built in Xvn; they are not proof Xvn itself
is secure — see [SECURITY.md](../SECURITY.md) and
[docs/STATUS.md](../docs/STATUS.md).
