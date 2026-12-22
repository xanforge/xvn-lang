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
- Modules: builtin `math json time random fs http`, or `.xvn` files (namespace access).
- Errors report `file:line:col` with source line and caret.

## Aliases
`elif` = else-if, `self` = `this`, `except` = `catch`. Builtin `Error` class:
`class MyError extends Error {}` then `throw MyError("msg")`, caught value has `.message`.
Stdlib modules: `math string random file fs time json http`.

## Garbage collection
The reference interpreter runs on Python, so memory is managed by the host
(CPython reference counting plus its cyclic collector) — Xvn programs never
free memory manually. `xvn_lang/gc_demo.py` demonstrates the mark-and-sweep
collector a native Xvn runtime would use: mark objects reachable from roots,
sweep the rest (handles cycles, unlike plain refcounting).
