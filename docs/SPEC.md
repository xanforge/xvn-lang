# Xvn Language Specification v1.0

## Grammar (EBNF-ish)
```
program    := statement*
statement  := let | const | fnDecl | classDecl | if | while | for | return
            | break | continue | try | throw | import | block | expr ";"?
let        := "let" IDENT ("=" expr)? ";"?
const      := "const" IDENT "=" expr ";"?
fnDecl     := "fn" IDENT "(" params? ")" block
classDecl  := "class" IDENT ("extends" IDENT)? "{" method* "}"
method     := "fn"? IDENT "(" params? ")" block
if         := "if" "(" expr ")" block ("else" (if | block))?
while      := "while" "(" expr ")" block
for        := "for" IDENT "in" expr block
try        := "try" block "catch" "(" IDENT ")" block
throw      := "throw" expr ";"?
import     := "import" (IDENT | STRING) ("as" IDENT)? ";"?
expr       := pipe
pipe       := ternary ("|>" ternary)*        // a |> f == f(a); a |> f(x) == f(a,x)
ternary    := or ("?" expr ":" ternary)?
or         := and (("or"|"||") and)*
and        := equality (("and"|"&&") equality)*
equality   := comparison (("=="|"!=") comparison)*
comparison := additive (("<"|"<="|">"|">=") additive)*
additive   := multiplicative (("+"|"-") multiplicative)*
multiplicative := power (("*"|"/"|"%") power)*
power      := unary ("**" power)?
unary      := ("-"|"!"|"not") unary | postfix
postfix    := primary ( "(" args? ")" | "[" expr "]" | "." IDENT
            | ("="|"+="|"-="|"*="|"/=") expr )*
primary    := NUMBER | STRING | "true"|"false"|"null"|"this"|"super"|IDENT
            | "(" expr ")" | "[" items? "]" | "{" pairs? "}"
            | "fn" "(" params? ")" block | match
match      := "match" expr "{" (pattern "=>" expr ","?)* "}"
pattern    := NUMBER | STRING | "true"|"false"|"null" | IDENT | "_"
```
## Semantics
- Lexically scoped; closures capture defining environment. `const` cannot reassign.
- Truthy: everything except `false`, `null`, `0`, `""`.
- `+` concatenates if either side is a string. `/` yields int when exact int division.
- String interpolation: `"{expr}"` inside double-quoted strings.
- Classes: single inheritance, `init` constructor, `this`, `super.method()`.
- `throw` any value; `catch` also receives runtime error messages as strings.
- Modules: builtin `math json time random fs file string http` + v2 `net dns
  crypto bytes struct regex csv sqlite os sys thread pentest`, or `.xvn` files
  (namespace access). Optional type annotations (`let x: int = 5;`,
  `fn add(a: int) -> int`) are checked at runtime in both engines.
- Errors report `file:line:col` with source line and caret.

## Aliases
`elif` = else-if, `self` = `this`, `except` = `catch`. Builtin `Error` class:
`class MyError extends Error {}` then `throw MyError("msg")`, caught value has `.message`.
Stdlib modules: `math string random file fs time json http net dns crypto
bytes struct regex csv sqlite os sys thread pentest`. Importing a module
shadows a same-named builtin (e.g. `import bytes;` replaces `bytes()`).

## Garbage collection
The reference interpreter runs on Python, so memory is managed by the host
(CPython reference counting plus its cyclic collector) — Xvn programs never
free memory manually. `xvn_lang/gc_demo.py` demonstrates the mark-and-sweep
collector a native Xvn runtime would use: mark objects reachable from roots,
sweep the rest (handles cycles, unlike plain refcounting).


## Security model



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
