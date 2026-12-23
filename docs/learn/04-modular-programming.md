# 04 — Modular programming

**Goal:** create `.xvn` modules, import them, and reuse code across
programs — including the standard library and installed packages.

## Why modules

One file is fine until it isn't. Modules let you:

- **Reuse** — write `greet` once, import it everywhere.
- **Isolate** — a module's top-level names live behind its namespace,
  so two modules can't accidentally overwrite each other.
- **Test in pieces** — import the module, exercise its functions,
  then wire up the main program.

## Your first module

`greet.xvn` — top-level names become the module's public surface:

```xvn
let version = "1.0";
fn hello(name) { return "Hello, {name}!"; }
fn shout(name) { return hello(name).upper(); }
```

`main.xvn`, in the same folder:

```xvn
import "greet.xvn" as greet;
print(greet.hello("Blxkhearted Xvn"));
print(greet.shout("witness"));          // HELLO, WITNESS!
print(greet.version);                   // 1.0
```

Run `xvn main.xvn` from anywhere — imports resolve **beside your file**
first, then the bundled `lib/` (where `pentest` lives), then
`~/.xvn/lib` (installed packages), then `$XVN_PATH`.

Design rules that keep modules clean:

- Export functions and constants; keep scratch variables out of the
  top level, or prefix them `_private` by convention.
- A module should not print or run work just because it was imported —
  importing is loading, not executing a program. (Top-level code does
  run once on import; keep it to definitions and setup.)
- One responsibility per module: `greet` greets, `calc` calculates.

## Standard library modules

```xvn
import math;   print(math.sqrt(81));            // 9
import json;   let d = json.parse("{\"rr\": 12}"); print(d.rr);
import string; print(string.upper("witness"));
import fs;     fs.write("notes.txt", "grind"); print(fs.read("notes.txt"));
import crypto; print(crypto.sha256("abc"));
import net;    let r = net.http_get("https://example.com"); print(r.status);
```

Also available: `random`, `time`, `regex`, `csv`, `sqlite`, `bytes`,
`struct`, `dns`, `os`, `sys`, `thread`, `http`. The full tour is
Module 6 of [../CURRICULUM.md](../CURRICULUM.md).

## Packages: sharing modules properly

```bash
xvn init myapp            # xvn.json + main.xvn
xvn pkg install somelib   # resolve, install, write xvn.lock.json
xvn pkg install           # reproduce exact deps from the lockfile
xvn pkg list
xvn pkg publish           # publish your package to the local registry
```

`xvn.json` declares dependencies with semver specs (`"^1.2.0"`,
`"~1.2.0"`, `">=1.0 <2.0"`, exact, `"*"`); the lockfile pins exact
versions with sha256 integrity so installs are reproducible. Installed
packages import like stdlib: `import somelib;`. Honest limit: the
registry is local/filesystem-based until a hosted registry exists — the
manifest, resolver and lockfile formats are the hosted-ready part.
Details: [../INSTALL.md](../INSTALL.md).

## Checkpoint

```bash
xvn examples/learn/04-modules/main.xvn
```

```
Hello, Blxkhearted Xvn!
HELLO, WITNESS!
greet version 1.0, sqrt(81) = 9
```

Note it works from any working directory — that is the beside-your-file
import rule doing its job.

## Exercises

1. Split a calculator: `calc.xvn` with `add`/`sub`/`mul`, `main.xvn`
   importing it and printing one result from each.
2. Add a `farewell(name)` to `greet.xvn` and use it from `main.xvn`
   without touching `hello`.
3. Import `json`, parse `'{"pair":"XAUUSD","rr":12}'`, print both fields.
4. Run `xvn init demo`, read the generated `xvn.json`, and explain each
   field in one sentence.

<details><summary>Solutions</summary>

1. `calc.xvn`: `fn add(a,b){return a+b;}` etc. `main.xvn`:
   `import "calc.xvn" as calc; print(calc.add(2,3));`
2. `fn farewell(name) { return "Stay sharp, {name}."; }`
3. `import json; let d = json.parse("{\"pair\":\"XAUUSD\",\"rr\":12}");`
   `print("{d.pair} 1:{d.rr}");`
4. Name/version identify the package; dependencies declare what
   `xvn pkg install` must resolve and lock.

</details>

Next: [05 — Building real applications](05-real-applications.md)
