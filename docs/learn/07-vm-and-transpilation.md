# 07 — Advanced: bytecode VM & transpilation

**Goal:** understand Xvn's three engines, read bytecode, run the VM,
transpile to C — and know exactly where each engine's limits are.

## One language, three engines

```
source ──▶ lexer ──▶ parser ──▶ AST ──┬─▶ tree-walking interpreter (reference)
                                      ├─▶ bytecode compiler ──▶ stack VM
                                      └─▶ C transpiler ──▶ cc ──▶ native binary
```

| Engine | Command | Coverage | Use it for |
|---|---|---|---|
| Interpreter | `xvn file.xvn` | full language | everyday running, reference behaviour |
| Bytecode VM | `xvn vm file.xvn` | full language | speed, learning how VMs work |
| C transpiler | `xvn c file.xvn` | int/string/int-list subset | native binaries for compute code |

The conformance suite ([../../CONFORMANCE.md](../../CONFORMANCE.md))
runs the same programs on every engine and diffs the output — that is
what "the engines agree" means, verified rather than asserted. The
engine × feature matrix is [../COMPATIBILITY.md](../COMPATIBILITY.md).

## The bytecode VM

The compiler turns the AST into stack-machine instructions: push values,
operate, call, jump. Local variables live in numbered slots; closures
capture cells (`NEW_CELL` / upvalues).

```bash
xvn vm examples/learn/07-vm-transpile.xvn     # same output as interpreter
xvn dis examples/learn/07-vm-transpile.xvn    # read the bytecode
```

```
== <main> params=[] locals=6 ==
   0 NEW_CELL         0
   1 MAKE_FUNCTION    0
   2 STORE_LOCAL      0
   3 NEW_CELL         1
   4 LOAD_CONST       1  ; 0
   5 STORE_LOCAL      1
   6 LOAD_GLOBAL      range
   ...
  17 JUMP_IF_FALSE    36
```

How to read it:

- `LOAD_CONST` / `LOAD_LOCAL` / `LOAD_GLOBAL` push a value.
- `BINARY <`, `CALL n`, `LEN` consume values and push results.
- `JUMP_IF_FALSE` is how `if` and loops branch.
- `MAKE_FUNCTION` + `NEW_CELL` is a closure being born (module 03) —
  the cell is the shared box the inner function keeps alive.
- `BUILD_CLASS`, `SETUP_TRY`/`THROW`, `IMPORT`, `LOAD_THIS`,
  `CALL_SUPER` cover classes, errors and modules — the VM runs the
  full language, not a subset.

Optional type annotations (`fn add(a: int, b: int) -> int`) are checked
at runtime in the VM. Resource caps apply here too:
`xvn vm --sandbox file.xvn` runs untrusted code under the same policy
as the interpreter sandbox (see [../../SECURITY.md](../../SECURITY.md)).

## Transpiling to C

```bash
xvn c examples/learn/07-vm-transpile.xvn > app.c
cc -O2 -o app app.c
./app
# fib sum 0..9 = 88
# list length 4, first 3
```

The transpiler infers C types — `long long` for ints, `char*` for
strings, a small `XvnList` struct for int lists — and emits plain,
readable C with forward declarations. String concatenation,
interpolation, equality, `str()`, list literals/index/`push`/`len`,
for-in-list and printing are covered.

**Honest limit:** classes, maps, closures over mutable state, try/catch
and stdlib imports are outside the C subset. The transpiler raises a
clear `CompileError` for them instead of emitting wrong C. That refusal
is deliberate: a loud "not supported yet" beats a silent miscompile.
Write compute kernels (fib, checksums, parsers over ints/strings) in
the subset when you want a native binary; keep application logic on
the interpreter/VM.

## Self-hosting, briefly

`selfhost/lexer.xvn + parser.xvn + interpreter.xvn` is Xvn written in
Xvn, bootstrapped by the Python reference; its output matches the
reference on the example suite (test-verified), and
`selfhost/compiler.xvn` emits bytecode listings. Limits, stated plainly:
builtin-module imports are not supported in the self-hosted interpreter,
and level-2 self-hosting (the self-hosted interpreter running itself)
is too slow to verify today, so it is not claimed. Maturity is a
roadmap, not a slogan: packaged distribution first, then wider C
coverage and native runtime work.

## Checkpoint

One program, three engines, identical output:

```bash
xvn    examples/learn/07-vm-transpile.xvn
xvn vm examples/learn/07-vm-transpile.xvn
xvn c  examples/learn/07-vm-transpile.xvn > /tmp/app.c && cc -o /tmp/app /tmp/app.c && /tmp/app
# all three: fib sum 0..9 = 88 / list length 4, first 3
```

Then break the subset on purpose: add a class to the file and watch
`xvn c` refuse while `xvn` and `xvn vm` still run it.

## Exercises

1. `xvn dis examples/fib.xvn` — find `MAKE_FUNCTION` and `CALL`. Which
   instructions implement the `if (n < 2)` test?
2. Time `fib(25)` on the interpreter vs the VM vs compiled C. Which
   wins, and by roughly how much? (Benchmarks: `benchmarks/bench.py`.)
3. Write an int-only checksum function, transpile it, and call the
   binary from your module 05 CLI. What did you gain, what did you lose?
4. Add a map to the checkpoint program. Predict each engine's behaviour
   before running all three.

<details><summary>Solutions</summary>

1. A comparison (`BINARY <`) feeding `JUMP_IF_FALSE` to the recursive
   branch; `CALL` appears twice for `fib(n-1)` and `fib(n-2)`.
2. C by orders of magnitude, VM ahead of the tree-walker — measure on
   your machine; do not quote numbers you did not run.
3. Gain: native speed and a standalone binary. Lose: dynamic features
   and stdlib — the boundary must stay in the int/string/list subset.
4. Interpreter and VM run it; `xvn c` raises `CompileError` naming the
   unsupported construct.

</details>

## Where next

You have the full arc: install → fundamentals → intermediate → modules
→ real applications → security tools → engines. Continue with the
owner-mastery [../CURRICULUM.md](../CURRICULUM.md) (stdlib, networking,
binary data, tooling, internals), keep the
[build-things strategy](README.md#the-build-things-strategy): one real
tool per module, authorized labs, honest limits, sample output as proof.
