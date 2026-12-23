# Learn Xvn — the roadmap

A practical course in **Xvn**, the programming language by
**Blxkhearted Xvn**. Seven modules, in order. Every module ends with a
checkpoint program in [`examples/learn/`](../../examples/learn/) that you
can run, break, and rebuild — the course is verified by tests, so every
checkpoint output in these pages is real.

| # | Module | You will be able to… | Checkpoint |
|---|---|---|---|
| 01 | [Meet Xvn](01-meet-xvn.md) | install Xvn, run your first program with `xvn run` | `01-hello.xvn` |
| 02 | [Language fundamentals](02-fundamentals.md) | use variables, types, operators, strings, conditionals, loops, functions | `02-fundamentals.xvn` |
| 03 | [Intermediate programming](03-intermediate.md) | work with collections, errors, classes, closures, pattern matching | `03-intermediate.xvn` |
| 04 | [Modular programming](04-modular-programming.md) | create `.xvn` modules, import them, reuse code, use packages | `04-modules/main.xvn` |
| 05 | [Building real applications](05-real-applications.md) | build a CLI with HTTP, input validation and reporting | `05-report-cli.xvn` |
| 06 | [Security tools tutorial](06-security-tools.md) | assess **your own lab** with directory discovery, JWT and CORS checks | `06-security-lab.xvn` |
| 07 | [Advanced: bytecode VM & transpilation](07-vm-and-transpilation.md) | read bytecode, run the VM, transpile to C, know each engine's limits | `07-vm-transpile.xvn` |

## How to use this course

1. **Type every example yourself.** Reading code is not writing code.
2. **Run it** with `xvn file.xvn` (or `xvn run file.xvn`). Break it on
   purpose and read the error — errors carry `file:line:col` and a caret.
3. **Do the exercises before opening the solutions.** Each module has
   3–4, with solutions folded away.
4. **Finish the checkpoint** from memory, then diff against
   `examples/learn/`.

No install yet? Use the browser editor at
[xvn-studio.vercel.app](https://xvn-studio.vercel.app) for modules 01–03;
from module 04 on you want the real CLI (modules, files, network).

## The build-things strategy

Xvn grows by dogfooding: the language is tested by building real tools
with it — the eight security assessment tools in
[`examples/pentest/`](../../examples/pentest/) are pure Xvn programs on a
shared library, not syntax demos. Copy that strategy for your own
learning:

- **Build one small, real thing per module** — a calculator, a report
  CLI, a lab checker — instead of ten toy snippets.
- **Show, don't claim.** A runnable program with sample output is proof;
  "I know Xvn" is not. Keep the checkpoint programs in your portfolio.
- **Stay authorized.** Security tools in module 06 are for systems you
  own or have written permission to test (your lab, a bug-bounty
  program's scope, a client engagement). That line is the whole
  difference between a pentester and a criminal.
- **State limits honestly.** Assessment tools demonstrate what Xvn can
  build; they do not prove Xvn itself is secure. Plain `xvn file.xvn`
  runs with your full privileges — see [SECURITY.md](../../SECURITY.md)
  and the `--sandbox` / `--isolated` modes before running untrusted code.

## Where to go after module 07

- [CURRICULUM.md](../CURRICULUM.md) — the full owner-mastery course
  (stdlib tour, networking, binary data, tooling, internals, design).
- [SPEC.md](../SPEC.md) — grammar and semantics.
- [COMPATIBILITY.md](../COMPATIBILITY.md) — engine × feature matrix.
- [TUTORIAL.md](../TUTORIAL.md) — the 15-minute tour.

*Witness is the voice. Start with [01 — Meet Xvn](01-meet-xvn.md).*
