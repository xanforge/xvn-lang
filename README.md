# Xvn

**Xvn** is a programming language by **Blxkhearted Xvn**. Files end in `.xvn`.
Clean syntax, closures, classes, pattern matching, pipes — a full-blown
general-purpose language: networking, crypto, sqlite, threading, pentesting
tools, bytecode VM, C transpiler, self-hosted interpreter, package manager.
Built for scripts, automation, trading tools, security work and learning how
languages work under the hood.

> **Try it in your browser — no install:** [Xvn Studio](https://xvn-studio.vercel.app)
> Write and run Xvn on phone or desktop; code auto-formats as you type.
> Full language (net/crypto/sqlite/thread/pentest stdlib) runs from this repo.

[![Open VSX](https://img.shields.io/open-vsx/v/xanforge/xvn-studio?label=Open%20VSX)](https://open-vsx.org/extension/xanforge/xvn-studio)
[![Open VSX downloads](https://img.shields.io/open-vsx/dt/xanforge/xvn-studio)](https://open-vsx.org/extension/xanforge/xvn-studio)

## ⚠️ Security: Xvn is not a sandbox by default

Plain `xvn file.xvn` runs with your full user privileges — filesystem,
network, environment, sqlite, sockets — same as Python or Node.
**Never run untrusted `.xvn` code that way.**

For untrusted code:

```bash
xvn run --sandbox file.xvn            # capability sandbox: no fs/net/os/
                                      # sys/sqlite/thread/file imports,
                                      # step/time/allocation/output caps
xvn run --isolated --timeout 5 file.xvn
                                      # sandbox in a subprocess with POSIX
                                      # rlimits (CPU/memory/file/no-file)
                                      # + wall-clock kill
xvn vm --sandbox file.xvn             # same policy on the bytecode VM
```

Honest limit: `--sandbox` is in-process capability restriction, not OS
isolation. `--isolated` adds process + rlimit isolation but is still not
a container/VM — run truly hostile code inside one. Resource caps
(steps, timeout, string/list/int size, output, regex ReDoS guard) apply
in sandbox mode; `--timeout`/`--max-steps` can also bound normal runs.

## Editor — Xvn Studio extension
Syntax highlighting, snippets, auto-format as you type, completions/hover,
and a ▶ Run button (bundled interpreter; only Python 3.9+ required) for
VS Code-compatible editors via [Open VSX](https://open-vsx.org/extension/xanforge/xvn-studio)
(VSCodium, Gitpod, Codespaces and other open editors). Search **Xvn Studio**
in Extensions, or install by ID:

```bash
code --install-extension xanforge.xvn-studio
```

No install? Use the web editor: [xvn-studio.vercel.app](https://xvn-studio.vercel.app).
Extension source lives in [`vscode-xvn/`](vscode-xvn/).

```xvn
fn fib(n) {
  if (n < 2) { return n; }
  return fib(n - 1) + fib(n - 2);
}
for i in range(10) { print(fib(i)); }

class Dog extends Animal {
  speak() { return super.speak() + " — woof"; }
}

let label = match score { 100 => "perfect", n => "scored {n}" };
let total = [1, 2, 3] |> sum;
```

## Install / run
Requires Python 3.9+ (stdlib only, no dependencies).
```bash
pip install .            # provides the `xvn` command
xvn examples/hello.xvn   # run a program
xvn repl                 # interactive REPL
xvn check file.xvn       # parse only
xvn vm file.xvn          # bytecode VM (full language)
xvn dis file.xvn         # disassemble bytecode
xvn c file.xvn           # transpile int/string/list subset to C
xvn fmt|lint|debug|profile file.xvn
xvn pkg init|publish|install <name>|list
xvn --version
```
Or without installing: `python3 -m xvn_lang examples/hello.xvn`

## Tour
- Variables: `let x = 5;` `const PI = 3.14159;` compound `x += 1;`
- Types: numbers, strings (interpolation `"{name}"`), bools, `null`, lists, maps
- Control: `if/else`, `while`, `for x in list`, `break`, `continue`, ternary `a ? b : c`
- Functions: `fn add(a,b){ return a+b; }`, anonymous `fn(x){...}`, closures, recursion
- Classes: `class`, `init`, `this`, `extends`, `super.method()`
- Errors: `try { throw "boom"; } catch(e) { print(e); }`
- Modules: `import math;` `import "util.xvn" as util;`
- Match: `match x { 1 => "one", _ => "other" }`; pipe: `value |> fn`
- Comments: `// line` and `/* block */`

Builtins: `print len type str int float bool bytes input range assert abs min
max sum sorted reversed enumerate zip map filter keys values json_parse
json_stringify read_file write_file now sleep random_int random_float http_get`
Modules: `math json time random fs http string` + v2 `net dns crypto bytes
struct regex csv sqlite os sys thread`. Methods on strings/lists/maps/bytes:
`.upper() .split() .push() .map() .filter() .sort() .keys() .hex()` and more.

## Pentesting (authorized targets only)
`pentest` is written in Xvn itself (`xvn_lang/lib/pentest.xvn`) on net/crypto/dns.
Every active function refuses until `pentest.authorize(true)`:
```xvn
import pentest;
pentest.authorize(true);  // only systems you own / have written permission for
print(pentest.scan_common("127.0.0.1"));
print(pentest.header_audit("http://127.0.0.1:8080/").grade);
print(pentest.hash_id("5d41402abc4b2a76b9719d911017c592"));
```
Tools (all written in Xvn): `examples/pentest/portscan.xvn`,
`header-audit.xvn`, `hashid.xvn`, `dir-enum.xvn` (path discovery),
`web-audit.xvn` (tech fingerprint, cookie flags, HTTP methods, CORS
reflection, open redirect, robots.txt in one pass), `jwt-audit.xvn` and
`secrets-scan.xvn` (offline, redacted findings). Library functions:
`port_scan scan_common banner_grab header_audit subdomain_enum hash_id
crack_hash dir_enum cors_check open_redirect cookie_audit
tech_fingerprint http_methods robots jwt_audit secrets_scan`.
Raw web tools speak HTTP/1.0 (no TLS in `net.connect`), so they are
http-only and refuse https URLs rather than failing silently.

## Engines
Tree-walking interpreter (reference) · bytecode VM with classes/try/match/
imports (`xvn vm`) · C transpiler for int/string/list programs (`xvn c`) ·
self-hosted interpreter in `selfhost/` (Xvn written in Xvn, test-verified
against the reference on all examples).

See [docs/CURRICULUM.md](docs/CURRICULUM.md) — owner mastery course, basics
to master — [docs/SPEC.md](docs/SPEC.md) for the grammar,
[docs/TUTORIAL.md](docs/TUTORIAL.md) to learn it,
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the engine/platform
matrix and [SECURITY.md](SECURITY.md) for the security boundaries.
Demos and verifiable evidence for this and sibling projects:
<https://alien-season.vercel.app/proof> (official hub:
<https://alien-season.vercel.app/links>). Examples in `examples/`
(hello, fib, fizzbuzz, classes, todo, SEV calculator, memecoin ladder,
pentest tools). VSCode highlighting in `vscode-xvn/`.

## Honest limits
C transpiler subset is int/string/list (classes/maps/closures raise
CompileError); package registry is local (`~/.xvn/registry`) until hosted;
threading is async-lite over host threads (shared state needs care);
level-2 self-host (self-host running itself) too slow to verify yet;
GC is host Python GC + mark-sweep demo.

## Tests
```bash
python3 -m unittest discover -s tests   # incl. feature-by-feature conformance
python3 -m unittest tests.test_conformance -v
```
See [CONFORMANCE.md](CONFORMANCE.md) for the pass/fail matrix per feature
and engine (tree-walker / VM / self-host / C), and the honest limits.

MIT License. By Blxkhearted Xvn.

## Compiler stages
- **Stage 1 — Bytecode VM** (`xvn_lang/bytecode.py`): stack VM, numbered local
  slots (cells, so loop closures capture per iteration), closures via
  upvalues, disassembler (`xvn dis file.xvn`, run with `xvn vm file.xvn`).
  Full language: variables/const, lists/maps, control flow, functions/
  closures/recursion, classes/inheritance/super, try/catch/throw, match,
  pipe, imports (builtin + `.xvn` files), host methods, type annotations
  (`let x: int = 5;`, `fn add(a: int) -> int`) checked at runtime in both
  engines. Conformance-verified against the tree-walker (CONFORMANCE.md).
- **Stage 2 — Self-hosted compiler** (`selfhost/compiler.xvn`): lexer/parser/
  codegen in Xvn emitting symbolic bytecode:
  `xvn selfhost/compile_main.xvn examples/fib.xvn`
- **Stage 3 — C transpiler** (`xvn_lang/ctranspile.py`, `xvn c file.xvn`):
  int/string/list-of-int subset (functions, recursion, loops, pipe,
  interpolation, print) to C; compile with `cc -O2`. Classes/maps/closures/
  match/try raise CompileError.
- Benchmark fib(25), this machine: tree-walker 2.39s, VM 1.45s, C ~0.001s
  (`python3 benchmarks/bench.py`).
