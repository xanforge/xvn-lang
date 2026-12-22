# Xvn conformance

Feature-by-feature conformance suite for the advertised Xvn v2.0.0 surface.
Every advertised feature below has at least one executable case; anything
that does not pass is listed under **Known limits**, not hidden.

## Run it

```bash
python3 -m unittest discover -s tests          # everything, incl. conformance
python3 -m unittest tests.test_conformance -v  # conformance only (~35s)
```

Cases live in `tests/conformance/cases/<area>/*.xvn`, each with a sibling
`.expected` file holding its exact stdout. A header directive picks the
engines the case must pass on:

```xvn
// conformance: engines=interp,vm,selfhost,c
// conformance: expect-error=<substring>   // error cases, no .expected
```

Engines: `interp` tree-walking reference, `vm` bytecode VM, `selfhost`
`selfhost/main.xvn` running the case, `c` C transpiler output compiled
with `cc -O2` and run (skipped if no `cc`). Cases run in an isolated temp
copy of their directory, with `XVN_HOME` redirected and `XVN_ALLOW_EXEC`
unset, so fs/pkg/os cases cannot touch the repo or the real registry.
Tooling, CLI, REPL and localhost-lab (net/http/pentest) conformance is in
`tests/test_conformance.py` alongside the case runner.

## Matrix (2026-12-22, Python 3.12, this machine)

54 cases, 136 engine runs (interp 53, vm 54, selfhost 25, c 4), 6 of them
error cases. Plus 14 tooling/lab test methods in `test_conformance.py`.
Full repo suite: 63 tests, all passing at time of writing (41 pre-existing
+ 16 conformance + 6 audit regressions from a parallel change).

| Area | Cases | Engines | Result |
|---|---|---|---|
| 01 syntax: arithmetic/precedence, comparison/logic, truthiness + short-circuit, strings/interpolation/escapes/methods, lists, maps, let/const/shadowing, comments, types/builtins, index/member assign | 10 | interp, vm, selfhost | PASS |
| 02 control: if/elif/else, else-if, while/for (list/map/string/number), break/continue nested, ternary, fizzbuzz | 4 | interp, vm, selfhost (+c fizzbuzz) | PASS |
| 03 functions/closures: recursion, anonymous, counter + loop capture + outer mutation + self-reference, higher-order map/filter/sort-by/each, type annotations (let/param/return/assign), arity error | 5 | interp, vm (+selfhost recursion/closures) | PASS |
| 04 classes: inheritance, super.method, super.init, self alias, override, stateful methods, custom Error + except alias | 4 | interp, vm, selfhost | PASS |
| 05 match/pipe: literal/bind/wildcard arms, string/bool/null patterns, no-match null, pipe + pipe-with-args + chains | 2 | interp, vm, selfhost | PASS |
| 06 errors: throw any value, runtime errors catchable (div/mod/index/assert), nested try, return-in-try, const reassign, undefined var, undeclared assign, syntax error, unknown module | 7 | interp, vm (+selfhost try) | PASS |
| 07 modules/stdlib: math, json, string, time, random (seeded), fs, file, crypto (hash/hmac/base64/hex/pbkdf2), bytes, struct, regex, csv, sqlite, os, sys, thread, dns, net basics, file-module import, import alias | 15 | interp, vm | PASS |
| 07 net/http lab: port_open, http_get/request, raw socket, http_serve, http module + builtin (127.0.0.1 lab server) | unittest | interp | PASS |
| 08 VM parity: every case above marked vm, examples interp-vs-vm stdout, disassembler output, break-outside-loop CompileError | 2 + parity | vm | PASS |
| 09 C transpiler: int arithmetic/recursion, strings/lists/interpolation, loops/pipe/ternary/break/continue compiled + run; class/map/closure/match/try raise CompileError | 3 + limits | c (+interp, vm) | PASS (subset) |
| 10 self-host: feature program, 25 marked cases, all `examples/*.xvn` vs reference, self-hosted compiler emits bytecode for fib | 1 + marked | selfhost | PASS (limits below) |
| 11 pentest guard: every active fn refuses before `authorize(true)`, hash_id offline, crack_hash after authorize, revoke re-refuses; authorized port_scan/header_audit/banner_grab vs 127.0.0.1 lab | 1 + lab | interp, vm | PASS |
| 12 tooling: fmt idempotent + semantics-preserving on examples, `fmt --check` both flag orders, lint (unused/unreachable/clean/error), pkg init/publish/list/install + import roundtrip, debug trace, profile counts, CLI version/help/check/dis/c, REPL, GC demo, VSCode JSON assets | unittest | — | PASS |

## Fixes made to reach this matrix

Conformance probing found real parity gaps; all fixed, each now covered
by a case above:

- Tree-walker ignored type annotations entirely (VM checked them). Now
  checked on let/param/return/reassignment in both engines.
- VM closures were not callable from host methods: `[1,2].map(fn…)`,
  `.reduce`, `.sort(fn…)`, builtin `map`/`filter`, `thread.parallel_map`
  all failed under `xvn vm`. Host callbacks now route back into the VM.
- VM loop closures captured the loop variable by reference (`0,0,0`
  became `2,2,2`); slots are now cells, fresh per iteration/let/catch/
  match-bind, matching the tree-walker.
- VM allowed const reassignment and assignment to undeclared variables;
  both now error like the tree-walker, and are catchable.
- VM runtime errors (index out of range, modulo by zero, `null + 1`)
  escaped as raw Python exceptions past `try/catch`; now `XvnError`s.
- VM arity error wording aligned with the tree-walker.
- `xvn fmt --check file` treated `--check` as the filename; the flag is
  now accepted before or after the path.
- `sys.platform` was a function while `os.platform()`/`sys.version()`
  suggested otherwise; it is now a string value (like Python's).
- Self-hosted parser handled only one `elif` and no `else if` after it;
  chained `elif`/`else if` now parse (recursive `parseIfRest` in
  `selfhost/parser.xvn`).

## Known limits (honest, not passing by omission)

- **C transpiler subset** is int/string/list-of-int: classes, maps,
  closures, match, try/catch raise `CompileError` (tested). Float/bool
  values print as integers, `**` is unsupported — do not transpile
  programs that rely on them.
- **Self-hosted interpreter** does not support importing builtin modules
  (`import math;` throws `builtin module import not supported yet`), so
  stdlib cases are interp/vm only. Level-2 self-host (self-host running
  itself) remains unverified/too slow. Type annotations parse but are
  not checked there.
- **No default arguments, variadics, static methods, class fields, or
  `instanceof`** — these are parse errors today, not advertised syntax.
- **`import bytes;` shadows the `bytes()` builtin** (module namespace
  wins, as with any import alias). Use `bytes.from_string(...)` after
  importing, or don't import it if you need the constructor.
- **Package registry is local** (`~/.xvn/registry`); publish/install is a
  same-machine roundtrip until a hosted registry exists.
- **Threading** is host threads over a shared interpreter; the cases
  cover spawn/join/parallel_map, not shared-mutable-state races.
- **`os.exec` stays guarded** behind `XVN_ALLOW_EXEC=1` (tested refused
  by default). Pentest active functions stay guarded behind
  `pentest.authorize(true)` (tested refused, revoked, and lab-only use).
- **GC** is host Python GC plus the mark-sweep demo in
  `xvn_lang/gc_demo.py` (tested as a demo, not a runtime collector).

## CI

`.github/workflows/ci.yml` runs `python -m unittest discover -s tests -v`
on Python 3.9–3.12, which includes this conformance suite (the C cases
use the runner's `cc`; they skip cleanly if it is ever absent), plus a
hello-world smoke run on both the tree-walker and the VM. The suite is
network-free except 127.0.0.1 lab servers and `dns.resolve("localhost")`.
