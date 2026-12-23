# Xvn compatibility matrix

What runs where, honestly labelled. "Full" = the advertised v2 surface;
"Subset" = documented limits, with a clean error outside them — never a
silent wrong answer. Feature-level pass/fail lives in
[CONFORMANCE.md](../CONFORMANCE.md); security boundaries in
[SECURITY.md](../SECURITY.md).

Last verified: 23 December 2026 — full suite **73 tests, all passing**
(`python3 -m unittest discover -s tests`, Python 3.12). CI runs the suite
on Python 3.9–3.12 (`.github/workflows/ci.yml`).

## Engines

| Capability | Tree-walker (reference) | Bytecode VM (`xvn vm`) | Self-hosted (`selfhost/`) | C transpiler (`xvn c`) | Xvn Studio (browser JS) |
|---|---|---|---|---|---|
| Variables, control flow, functions, closures | Full | Full | Full | Subset (int/string/list) | Subset |
| Classes, inheritance, `super` | Full | Full | Full | ❌ CompileError | Full |
| `match`, pipe `\|>`, ternary | Full | Full | Full | Pipe only | Full |
| `try/catch`, custom errors | Full | Full | Full | ❌ CompileError | Full |
| Type annotations (runtime-checked) | Full | Full | Full | Inferred/typed returns | Parsed |
| Builtin module imports (net/crypto/sqlite/…) | Full | Full | ❌ not supported | ❌ | math/string/random/json/time only |
| `.xvn` file imports | Full | Full | Full | ❌ | ❌ |
| Sandbox mode (`--sandbox`/`--isolated`) | Full | Full | ❌ | n/a (native binary) | n/a (browser sandbox) |
| Resource caps (steps/time/allocation) | Full | Full | ❌ | ❌ | Browser limits |
| Pentest stdlib (`lib/pentest.xvn`, authorized-only) | Full | Full | ❌ (needs net) | ❌ | ❌ |

## Platforms

| Platform | Status | Notes |
|---|---|---|
| Linux | ✅ Primary | Reference platform; `--isolated` uses POSIX rlimits |
| macOS | ✅ | POSIX; rlimits apply |
| Windows | ⚠️ Core language | Interpreter/VM run under Python 3.9+; `--isolated` rlimits are POSIX-only and degrade to timeout-only |
| Android (Termux) | ✅ | Python 3.9+ in Termux; or use Xvn Studio in the browser, no install |
| Browser | ⚠️ Subset | [Xvn Studio](https://xvn-studio.vercel.app) JS interpreter — no net/fs/pentest stdlib |
| Editor | ✅ | [Xvn Studio extension](https://open-vsx.org/extension/xanforge/xvn-studio) for VSCodium / VS Code-compatible editors; bundled interpreter, Python 3.9+ required. Microsoft Marketplace listing pending |

## Requirements

- Python **3.9+**, standard library only — no pip installs for the language.
- Optional: a C compiler (`cc`) for `xvn c` output and its conformance cases.
- Package registry is **local** (`~/.xvn/registry`) until a hosted registry
  exists; `xvn pkg` installs from local packages only.

## Known limits (not hidden)

- Level-2 self-hosting (self-host running itself) is too slow to verify yet.
- Threading is async-lite over host threads; shared state needs care.
- GC is the host Python GC plus a mark-sweep demo, not a custom collector.
- Default execution is **not** a sandbox — see [SECURITY.md](../SECURITY.md).
