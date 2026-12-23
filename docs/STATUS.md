# Xvn status: specification vs implementation vs experimental

Three different claims are easy to blur. This page keeps them separate:

- **Specified** — written down in [SPEC.md](SPEC.md). The intended language.
- **Implemented** — runs today, covered by the test suite
  (`python3 -m unittest discover -s tests`) and the feature matrix in
  [CONFORMANCE.md](../CONFORMANCE.md).
- **Experimental** — exists and runs, but the design, limits, or maturity
  may change. Do not build a business on it yet.
- **Not yet** — planned or known-missing. Named here so nobody has to guess.

Engine-by-engine detail lives in [COMPATIBILITY.md](COMPATIBILITY.md);
security boundaries in [../SECURITY.md](../SECURITY.md). Last reviewed
23 December 2026 against Xvn 2.1.0.

## Implemented (specified + tested)

| Area | Notes |
|---|---|
| Core syntax: `let/const`, functions, closures, recursion | Reference interpreter + bytecode VM + browser subset |
| Control flow: `if/elif/else`, `while`, `for-in`, `break/continue`, ternary | All engines |
| Classes, single inheritance, `this/self`, `super.method()` | Not in C transpiler (clean `CompileError`) |
| `match`, pipe `\|>`, string interpolation | Pipe only in C transpiler |
| `try/catch` (`except` alias), custom `Error` subclasses | Not in C transpiler |
| Lists, maps, string/list/map methods | — |
| `.xvn` file imports (nested, cached, circular = clean error) | Interpreter + VM + self-host; not browser/C |
| Builtin modules: `math string random json time fs file http net dns crypto bytes struct regex csv sqlite os sys thread` | Interpreter + VM; browser subset is `math/string/random/json/time` only |
| Optional type annotations, runtime-checked | `let x: int = 5;`, `fn add(a: int) -> int` |
| Sandbox + resource caps (`--sandbox`, `--isolated`, `--timeout`, `--max-steps`) | Capability restriction, **not** OS isolation — see SECURITY.md |
| Package manager: semver specs, transitive deps, `xvn.lock.json`, integrity hashes | Registry is local/filesystem (see Experimental) |
| CLI: `run vm dis c repl check fmt lint debug profile pkg doctor init -e -` | One common CLI for every program, incl. the security tools |
| Distribution: single-file `xvn.pyz` zipapp, installers, wheel, bundles + checksums | Zipapp needs Python 3.9+ present; see Experimental for native |
| Security assessment library `pentest` (authorized-only) | Pure Xvn logic on the Python-hosted runtime |

## Experimental (runs, may change)

| Area | Honest limit |
|---|---|
| Self-hosted interpreter (`selfhost/`, Xvn written in Xvn) | Runs the examples identically; no builtin-module imports; level-2 self-host (itself running itself) too slow to verify |
| C transpiler (`xvn c`) | Int/string/int-list subset only; classes/maps/try raise `CompileError` |
| Native binaries (PyInstaller) | Build machinery + release workflow exist; first tagged release pending, so download URLs are not live yet |
| Hosted package registry | Manifest/resolver/lockfile are hosted-ready formats; registry itself is local (`~/.xvn/registry`) |
| Threading (`thread` module) | Async-lite over host threads; shared state needs care |
| Browser interpreter (Xvn Studio / playground) | Subset: no net/fs/crypto/sqlite/pentest, no file imports |
| GC | Host Python GC + a mark-and-sweep demo (`gc_demo.py`), not a custom collector |
| VS Code extension | Live on Open VSX; Microsoft Marketplace listing pending |

## Specified but not (fully) implemented

- Anything in SPEC.md beyond the tables above should be treated as design
  intent until a conformance case proves it. The conformance matrix, not
  the spec, is the source of truth for "does it run".
- Static type checking: annotations are parsed and **runtime**-checked;
  there is no ahead-of-time type checker, generics, or interfaces.

## Not yet (named, not hidden)

- Native runtime / JIT — Xvn programs currently execute on a Python-hosted
  interpreter/VM (packaged so users don't configure Python, but Python
  3.9+ must be present for the zipapp; native binaries remove that).
- Hosted package registry with accounts/publishing.
- LSP server, step debugger with variable inspection.
- Async/await, channels, actors.
- Independent security certification — the audit in this repo is the
  author's own; the security tools are assessment tools, not proof that
  Xvn itself is secure.

## How to verify any claim on this page

```bash
python3 -m unittest discover -s tests   # full suite
xvn doctor                              # what runtime you actually have
xvn run examples/showcase/expense-report.xvn
```

If a claim here and the test suite disagree, the test suite wins and this
page is the bug — please file it.
