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
No Python configuration, no PYTHONPATH, no clone required.
Full guide: [docs/INSTALL.md](docs/INSTALL.md).

```bash
# Native binary (no Python at all) — GitHub Releases:
#   xvn-linux-x86_64 / xvn-windows-x86_64.exe / xvn-macos-arm64
# One-line installer (single-file zipapp; only needs Python 3.9+ present):
curl -fsSL https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.sh | sh
# Windows:  irm https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.ps1 | iex
# Or: pipx install xvn-lang   /   ./xvn.pyz hello.xvn (from the release bundle)

xvn doctor               # verify the installation
xvn init myapp           # new project (xvn.json + main.xvn)
xvn examples/hello.xvn   # run a program
xvn repl                 # interactive REPL
xvn -e 'print("hi");'    # one-liner
xvn check file.xvn       # parse only
xvn vm file.xvn          # bytecode VM (full language)
xvn dis file.xvn         # disassemble bytecode
xvn c file.xvn           # transpile int/string/list subset to C
xvn fmt|lint|debug|profile file.xvn
xvn pkg install <name>[@^1.2.0]  # deps: semver specs, transitive, lockfile
xvn pkg install          # reproduce from xvn.json + xvn.lock.json
xvn pkg update|remove <name>|publish|list
xvn --version
```
From source instead: `pip install .` or `python3 -m xvn_lang examples/hello.xvn`.
Build release artifacts: `python3 tools/build_dist.py` (zipapp + bundles +
checksums); native binaries: `pyinstaller xvn.spec`.

## Tour
- Variables: `let x = 5;` `const PI = 3.14159;` compound `x += 1;`
- Types: numbers, strings (interpolation `"{name}"`), bools, `null`, lists, maps
- Control: `if/else`, `while`, `for x in list`, `break`, `continue`, ternary `a ? b : c`
- Functions: `fn add(a,b){ return a+b; }`, anonymous `fn(x){...}`, closures, recursion
- Classes: `class`, `init`, `this`, `extends`, `super.method()`
- Errors: `try { throw "boom"; } catch(e) { print(e); }`
- Modules: `import math;` `import "util.xvn" as util;` — yes, programs
  import and reuse other `.xvn` files (nested imports resolve relative to
  the importing file; repeated imports are cached and share state;
  circular imports are a clean error). Resolution order: importing
  file's directory → bundled library (`pentest`) → installed packages
  (`$XVN_HOME/lib/<name>/`, multi-file) → `$XVN_PATH`. Same rules on the
  interpreter and the bytecode VM.
- Match: `match x { 1 => "one", _ => "other" }`; pipe: `value |> fn`
- Comments: `// line` and `/* block */`

Builtins: `print len type str int float bool bytes input range assert abs min
max sum sorted reversed enumerate zip map filter keys values json_parse
json_stringify read_file write_file now sleep random_int random_float http_get`
Modules: **177 importable modules** — core (`math json time random fs http
string net dns crypto bytes struct regex csv sqlite os sys thread pentest`)
plus a full standard library: math/statistics, text, data structures,
encoding, dates, finance/trading, Nigeria, web, security, files/system,
science and developer tools. Full catalogue with what every module does:
[docs/STDLIB.md](docs/STDLIB.md). Discover at runtime:

```xvn
import stdlib;
print(stdlib.count());             // 177
print(stdlib.describe("trading")); // what a module does
print(stdlib.search("median"));    // find modules by keyword
import statistics; print(statistics.mean([1, 2, 3]));
import nigeria;    print(nigeria.capital("Delta"));  // Asaba
```

Pure modules work in `--sandbox` mode; filesystem/process/network modules
are denied there. Methods on strings/lists/maps/bytes:
`.upper() .split() .push() .map() .filter() .sort() .keys() .hex()` and more.

## Security assessment tools written in Xvn (dogfooding)

Xvn is tested by building real tools with it. The eight tool groups below
are **security assessment tools** — they demonstrate what can be built in
Xvn; they are not proof that Xvn itself is secure (see
[SECURITY.md](SECURITY.md) for the language's own boundaries, including
that plain `xvn file.xvn` is not a sandbox).

**Authorized targets only.** Every active function refuses to run until
`pentest.authorize(true)` — your statement that you own the target or have
written permission to test it (your lab, a bug-bounty scope, a client
engagement). The CLI tools likewise require `--authorized`.

| # | Tool | What it does | Source |
|---|------|--------------|--------|
| 1 | Port scan + banner grab | TCP connect scan of common ports, service banners | [`examples/pentest/portscan.xvn`](examples/pentest/portscan.xvn) |
| 2 | Header audit | Missing security headers, A–F grade (http + https) | [`examples/pentest/header-audit.xvn`](examples/pentest/header-audit.xvn) |
| 3 | Web audit (one pass) | Tech fingerprint, cookie flags, risky HTTP methods, CORS reflection, open redirect, robots.txt | [`examples/pentest/web-audit.xvn`](examples/pentest/web-audit.xvn) |
| 4 | Directory / path discovery | Probes admin, `.env`, `.git/HEAD`, swagger, … (custom wordlist optional) | [`examples/pentest/dir-enum.xvn`](examples/pentest/dir-enum.xvn) |
| 5 | Subdomain enumeration | DNS resolution over a wordlist (library) | [`xvn_lang/lib/pentest.xvn`](xvn_lang/lib/pentest.xvn) |
| 6 | Hash ID + dictionary crack | Identify by length/charset; crack your own hash against a wordlist | [`examples/pentest/hashid.xvn`](examples/pentest/hashid.xvn) |
| 7 | JWT audit (offline) | `alg=none`, missing/expired `exp`, sensitive claims, empty signature (signature not verified) | [`examples/pentest/jwt-audit.xvn`](examples/pentest/jwt-audit.xvn) |
| 8 | Secrets scan (offline) | AWS/GitHub/Slack/Google keys, private keys, JWTs, generic assignments — findings redacted | [`examples/pentest/secrets-scan.xvn`](examples/pentest/secrets-scan.xvn) |

All eight sit on one library, [`xvn_lang/lib/pentest.xvn`](xvn_lang/lib/pentest.xvn)
(386 lines of Xvn): `port_scan scan_common banner_grab header_audit
subdomain_enum hash_id crack_hash dir_enum cors_check open_redirect
cookie_audit tech_fingerprint http_methods robots jwt_audit secrets_scan`.
Raw web tools speak HTTP/1.0 over `net.connect` so redirects and cookies
are seen exactly as sent; there is no TLS in `net.connect`, so they are
http-only and refuse https URLs rather than failing silently
(`header_audit` is the https route).

### Screenshots (real runs against a deliberately weak localhost lab)

![Web audit: fingerprint, cookie flags, risky methods, CORS, open redirect, robots.txt](docs/assets/xvn-web-audit.svg)

![Port scan, header audit and path discovery against the localhost lab](docs/assets/xvn-network-tools.svg)

![Offline tools: hash ID/crack, JWT audit, redacted secrets scan](docs/assets/xvn-offline-tools.svg)

### Example commands and sample output

Captured 2026-12-23 against a deliberately weak lab on
`http://127.0.0.1:8080` (reflected CORS, flagless cookie, TRACE/PUT
enabled, `/admin` + `/.env` exposed). Your targets will differ.

```bash
xvn examples/pentest/portscan.xvn 127.0.0.1 --authorized
# Scanning 127.0.0.1 (common ports)...
#   8080/tcp open
# 1 open port(s)

xvn examples/pentest/header-audit.xvn http://127.0.0.1:8080/ --authorized
# http://127.0.0.1:8080/ -> 200, grade F
# Missing security headers: [strict-transport-security, content-security-policy,
#   x-content-type-options, x-frame-options, referrer-policy, permissions-policy]

xvn examples/pentest/web-audit.xvn http://127.0.0.1:8080/ --authorized
# Tech: [Server: Apache/2.4 (lab), X-Powered-By: PHP/8.2, PHP, WordPress]
# Cookie session missing: [HttpOnly, Secure, SameSite]
# Methods: [GET, POST, OPTIONS, TRACE, PUT, DELETE]  risky: [TRACE, PUT, DELETE]
# CORS allow-origin=https://evil.example credentials=true vulnerable=true
# Open redirect (next): status=302 location=https://evil.example/ vulnerable=true
# robots.txt disallowed: [/admin, /private]
# robots.txt sitemaps: [http://127.0.0.1/sitemap.xml]

xvn examples/pentest/dir-enum.xvn http://127.0.0.1:8080 --authorized
#   200  /admin  (43 bytes)
#   200  /login  (43 bytes)
#   200  /.env  (43 bytes)
#   200  /robots.txt  (88 bytes)

xvn examples/pentest/hashid.xvn 5d41402abc4b2a76b9719d911017c592 words.txt --authorized
# MD5 (or NTLM)
# cracked: hello

xvn examples/pentest/jwt-audit.xvn <your-token>        # offline
# Header: {alg: none, typ: JWT}
#   ! alg=none: unsigned token accepted if server does not verify
#   ! no exp claim: token may never expire
#   ! empty signature segment

xvn examples/pentest/secrets-scan.xvn config.txt       # offline, redacted
#   AWS access key: AKIA...(20 chars)
#   GitHub token: ghp_...(36 chars)
#   generic secret assignment: pass...(26 chars)
# 3 potential secret(s), redacted
```

Or use the library directly:

```xvn
import pentest;
pentest.authorize(true);  // only systems you own / have written permission for
print(pentest.scan_common("127.0.0.1"));
print(pentest.header_audit("http://127.0.0.1:8080/").grade);
print(pentest.subdomain_enum("example.com", pentest.default_subdomains()));
```

### Standalone Xvn, or Python underneath? (the honest distinction)

- **The tools themselves are pure Xvn.** Every CLI tool is a `.xvn`
  program and all assessment logic — HTTP parsing, CORS/redirect/cookie
  checks, fingerprinting, JWT decoding, secrets patterns, redaction —
  lives in `pentest.xvn`. There is no Python code in the tools.
- **They are not standalone native binaries.** They run on the Xvn
  interpreter / bytecode VM, which is currently implemented in
  **Python 3.9+ (stdlib only)**. The primitives the tools call —
  `net` (sockets), `dns`, `crypto`, `regex`, `fs`, `sys` — are Python
  standard-library bindings in `xvn_lang/stdlib.py` /
  `xvn_lang/stdlib_ext.py`, the same way Python programs call C
  extensions. So: Xvn logic, Python-hosted runtime.
- The [Xvn Studio VS Code extension](https://open-vsx.org/extension/xanforge/xvn-studio)
  bundles the interpreter, but still needs Python 3.9+ installed.
- The browser [Xvn Studio](https://xvn-studio.vercel.app) runs a
  JavaScript subset without net/fs, so these tools do **not** run there.
- The self-hosted interpreter (`selfhost/`, Xvn written in Xvn) does not
  yet support builtin-module imports, and the C transpiler covers only
  the int/string/list subset — so the tools do not yet run on those
  engines. That is the current maturity line, stated plainly.
- Sibling project: the 60-tool
  [BX Pentest Toolkit](https://github.com/xanforge/bx-pentest-toolkit)
  is Python; these eight are the Xvn-written counterparts. Demos and
  evidence: <https://alien-season.vercel.app/proof>.

## Engines
Tree-walking interpreter (reference) · bytecode VM with classes/try/match/
imports (`xvn vm`) · C transpiler for int/string/list programs (`xvn c`) ·
self-hosted interpreter in `selfhost/` (Xvn written in Xvn, test-verified
against the reference on all examples).

**Learn Xvn:** [docs/learn/](docs/learn/README.md) — seven-module roadmap
(01 Meet Xvn → 02 Fundamentals → 03 Intermediate → 04 Modules →
05 Real applications → 06 Security tools on authorized labs →
07 Bytecode VM & transpilation), each with exercises and a runnable
checkpoint in `examples/learn/`, verified by `tests/test_learn_course.py`.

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
CompileError); package registry is local/filesystem (`~/.xvn/registry`, `$XVN_REGISTRY`) until hosted — resolver/lockfile formats are hosted-ready; zipapp needs Python 3.9+ present, native release binaries do not;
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
