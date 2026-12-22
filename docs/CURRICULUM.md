# Xvn Owner Mastery Curriculum
## From first print to owning the language — by Blxkhearted Xvn, for Blxkhearted Xvn

How to use: do each lesson in order. Type every example yourself, run it,
then do the exercise before reading the solution. `xvn file.xvn` runs,
`xvn repl` experiments, `xvn vm file.xvn` runs the bytecode VM,
`xvn dis file.xvn` shows bytecode, `xvn c file.xvn` transpiles to C.

---

## Module 1 — Basics
### 1.1 Hello, variables, interpolation
```xvn
let name = "Blxkhearted Xvn";
const RR_MIN = 8;
print("Witness is the voice — {name}, min RR 1:{RR_MIN}");
let score = 10; score += 5; print(score);
```
`let` = changeable, `const` = fixed (reassigning errors). Strings interpolate
any expression: `"{40 + 2}"` → `42`.
**Exercise:** print your name, age next year, and `7 * 6` in one interpolated line.
**Solution:** `let age = 24; print("Xvn, {age + 1}, {7 * 6}");`

### 1.2 Types
Numbers (`5`, `3.14`), strings, bools (`true/false`), `null`, lists
`[1,2,3]`, maps `{pair: "XAUUSD", rr: 12}`, bytes (Module 9).
`type(x)` names any value. Truthiness: `null`, `false`, `0`, `""` are false.
**Exercise:** print the type of each: `5`, `"x"`, `[1]`, `{a:1}`, `null`.
**Solution:** `print(type(5)); print(type("x")); ...` → number string list map null.

### 1.3 Decisions and loops
```xvn
if (rr >= 8) { print("take it"); } elif (rr >= 5) { print("watch"); } else { print("skip"); }
for i in range(5) { print(i); }
let n = 3; while (n > 0) { print(n); n -= 1; }
let label = match score { 100 => "perfect", 0 => "zero", n => "scored {n}" };
let size = rr >= 8 ? "full" : "none";
```
**Exercise:** FizzBuzz 1–15. **Solution:** see `examples/fizzbuzz.xvn`.

## Module 2 — Functions
```xvn
fn fib(n) { if (n < 2) { return n; } return fib(n-1) + fib(n-2); }
let double = fn(x) { return x * 2; };          // anonymous, first-class
print([1,2,3] |> map(double));                  // pipe into a function
fn counter(start) { let n = start; return fn() { n += 1; return n; }; }
let next = counter(10); print(next()); print(next());  // closure remembers n
```
Scope: inner functions see outer variables; `let` inside a block stays there.
Optional types: `fn add(a: int, b: int) -> int { return a + b; }` — checked
at runtime in the VM, used by the C transpiler.
**Exercise:** `make_multiplier(k)` returning a function. **Solution:**
`fn make_multiplier(k) { return fn(x) { return x * k; }; }`

## Module 3 — Data structures
```xvn
let xs = [3, 1, 2]; xs.push(4); print(xs.sort());
print(xs.map(fn(x) { return x * 10; }));
print(xs.filter(fn(x) { return x > 2; }));
let trade = {pair: "XAUUSD", rr: 12};
print(trade.pair); trade.rr = 15; print(trade.keys());
print("hello world".split(" ")); print("Witness".upper());
```
**Exercise:** sum of squares of `[1,2,3,4]` with map+reduce.
**Solution:** `print([1,2,3,4].map(fn(x){return x*x;}).reduce(fn(a,b){return a+b;}, 0));` → 30.

## Module 4 — Classes and errors
```xvn
class Animal {
  init(name) { this.name = name; }
  speak() { return this.name + " makes a sound"; }
}
class Dog extends Animal {
  speak() { return super.speak() + " — woof"; }
}
print(Dog("Rex").speak());
try { throw Error("no storyline, no trade"); }
catch (e) { print("caught: {e.message}"); }
```
**Exercise:** `class Account` with `deposit/withdraw/balance`, throw on overdraw.
**Solution:** store `this.balance`, guard `if (amount > this.balance) { throw Error("insufficient"); }`.

## Module 5 — Modules and files
```xvn
import math; print(math.sqrt(81));
import json; let data = json.parse("{\"rr\": 12}"); print(data.rr);
import fs; fs.write("notes.txt", "grind"); print(fs.read("notes.txt"));
import "util.xvn" as util;   // your own file; its top-level names become util.*
```
Import search order: beside your file → bundled `lib/` (pentest) →
`~/.xvn/lib` (installed packages) → `$XVN_PATH`.
**Exercise:** split a calculator into `calc.xvn` + `main.xvn` importing it.

## Module 6 — Standard library tour
| Module | Powers |
|---|---|
| math, random, time | sqrt/floor/pi, randint/choice, now/sleep |
| string, regex | upper/split/join; `regex.test/findall/replace/groups` |
| json, csv | parse/stringify; `csv.parse`, `csv.parse_map` |
| fs, os, sys | files; env/cwd/listdir/exec(guarded); argv/exit/platform |
| crypto | sha256/md5/sha1/sha512, hmac, base64, hex, pbkdf2 |
| bytes, struct | binary data; pack/unpack network formats |
| net, dns | sockets, HTTP client/server; lookup/resolve/reverse |
| thread | spawn/join, parallel_map (async-lite) |
| sqlite | open/execute/query — real database |

```xvn
import crypto; print(crypto.sha256("abc"));
import sqlite;
let db = sqlite.open();
db.execute("CREATE TABLE trades (pair TEXT, rr REAL)");
db.execute("INSERT INTO trades VALUES (?, ?)", ["XAUUSD", 12.5]);
print(db.query("SELECT pair, rr FROM trades"));
import thread;
print(thread.parallel_map(fn(x) { return x * x; }, [1,2,3,4]));
```
**Exercise:** store 3 trades in sqlite, query only rr ≥ 8. (WHERE rr >= 8.)

## Module 7 — Networking
```xvn
import net;
let sock = net.connect("127.0.0.1", 8080, 5);   // host, port, timeout
sock.send("hello\n");
print(sock.recv_text(4096));
sock.close();
print(net.port_open("127.0.0.1", 8080, 1.0));
let resp = net.http_get("https://example.com");
print(resp.status); print(resp.headers);
net.http_serve(8080, fn(req) { return "you asked for {req.path}"; }, 10);
```
**Exercise:** echo server + client in two files. Server: `net.listen(9000)`,
`accept()`, `recv_text`, `send` it back uppercased.

## Module 8 — Building pentesting tools (authorized only)
The `pentest` module is written in Xvn itself (`xvn_lang/lib/pentest.xvn`).
Every active function refuses until `pentest.authorize(true)` — your word
that the target is yours or in written scope (lab, bounty program, client).
```xvn
import pentest;
pentest.authorize(true);   // ONLY for targets you may test
print(pentest.port_scan("127.0.0.1", [22, 80, 443, 8080], 1.0));
print(pentest.scan_common("127.0.0.1"));
print(pentest.banner_grab("127.0.0.1", 8080, 2.0));
let audit = pentest.header_audit("http://127.0.0.1:8080/");
print("grade {audit.grade}, missing {audit.missing}");
print(pentest.subdomain_enum("example.com", pentest.default_subdomains()));
print(pentest.hash_id("5d41402abc4b2a76b9719d911017c592"));   // MD5
print(pentest.crack_hash("5d41402abc4b2a76b9719d911017c592", ["hello"], "md5"));
```
Ready tools: `examples/pentest/portscan.xvn`, `header-audit.xvn`, `hashid.xvn`
(each demands `--authorized`). Build your own the same way: net + crypto +
dns primitives, guard first, report clean.
**Exercise:** write `dircheck.xvn`: for paths `["/admin","/login","/.env"]`
on your lab server, print status codes via `net.request`.
**Solution sketch:** loop paths, `net.http_get(base + path).status`, flag 200s.
Never point it at systems outside your authorization — that is the line
between pentester and criminal, and the guard exists so you choose consciously.

## Module 9 — Binary data
```xvn
import bytes; import struct; import crypto;
let raw = bytes.from_string("hi"); print(raw.hex());       // 6869
let packet = struct.pack(">IH", [258, 7]);                 // network byte order
print(struct.unpack(">IH", packet));                       // [258, 7]
print(crypto.base64_encode("witness"));                    // d2l0bmVzcw==
```
Bytes are how protocols, files and hashes really move. `b"..."` in output
means bytes; `.decode()` turns them back into text.

## Module 10 — Tooling like a pro
```bash
xvn fmt file.xvn        # formatter (idempotent)
xvn lint file.xvn       # unused vars, unreachable code, long lines
xvn check file.xvn      # parse only
xvn debug file.xvn      # line-trace debugger-lite
xvn profile file.xvn    # calls + seconds per function
xvn pkg init mylib      # xvn.json + main.xvn
xvn pkg publish         # into local registry ~/.xvn/registry
xvn pkg install mylib   # then: import mylib;
xvn pkg list
```
**Exercise:** publish a `sev` package with an RR function, install it,
import it from another folder.

## Module 11 — How Xvn works inside (owner level)
Pipeline: source → **lexer** (`xvn_lang/lexer.py`, text→tokens) →
**parser** (`parser.py`, tokens→AST, recursive descent) → three engines:
1. **Tree-walking interpreter** (`interpreter.py`) — full language, reference.
2. **Bytecode VM** (`bytecode.py`) — compiler emits opcodes (`LOAD_LOCAL`,
   `CALL`, `BUILD_CLASS`, `SETUP_TRY`…), stack VM executes with local slots
   and closure upvalues. Full language since v2. `xvn dis` shows it.
3. **C transpiler** (`ctranspile.py`) — int/string/list subset → C → native.
   Type inference picks `long long` / `char*` / `XvnList*`.
**Self-hosting:** `selfhost/lexer.xvn + parser.xvn + interpreter.xvn` is Xvn
written in Xvn, bootstrapped by the Python reference; output matches on all
examples (test-verified). `selfhost/compiler.xvn` emits bytecode listings.
**GC:** host Python GC reclaims objects; `gc_demo.py` shows mark-sweep.
**Exercise:** `xvn dis examples/fib.xvn`, find `MAKE_FUNCTION` and `CALL`.
Then add a `**` fast path or a new builtin in `stdlib.py` and test it —
that is owning a language: you can change it.
**Solution path:** builtin = one entry in `install_builtins`; module =
one branch in `builtin_module`/`stdlib_ext.ext_module`; syntax = lexer
token + parser rule + interpreter eval + VM opcode + C case (or honest
CompileError). Every layer has tests in `tests/`.

## Module 12 — Design decisions and roadmap (master)
- Dynamic types + optional annotations: fast to write, types where they pay.
- `this`/`super`, `match`, pipes `|>`: borrowed from JS/Rust/Elixir, kept small.
- Guarded power: `os.exec` needs `XVN_ALLOW_EXEC=1`; pentest needs authorize.
- Honest subsets: C transpiler refuses classes/maps instead of emitting wrong C.
- Roadmap: hosted package registry, VM JIT experiments, wider C subset
  (maps/classes), level-2 self-host verification, native binary releases.
**Final exercise (master):** design one feature Xvn lacks (e.g. `switch`
fallthrough, decorators, async/await sugar over thread). Write the SPEC
entry, implement in interpreter + VM, add tests, update this curriculum.
When you can do that end-to-end, you don't just use Xvn — you own it.

---
*Xvn v2.0.0 — Witness is the voice.*
