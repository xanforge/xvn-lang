# 01 — Meet Xvn

**Goal:** know what Xvn is, why it exists, install it, and run your first
program with `xvn run`.

## What Xvn is

Xvn is a general-purpose programming language by **Blxkhearted Xvn**.
Files end in `.xvn`. It has clean syntax, closures, classes, pattern
matching and pipes, plus a standard library for networking, crypto,
sqlite, threading and security assessment — and three engines under the
hood (interpreter, bytecode VM, C transpiler; module 07).

Why it exists: one language you can script in, build real tools in, and
fully understand — the implementation is small enough to read, and the
interpreter is also written in Xvn itself (`selfhost/`). It is built for
scripts, automation, trading tools, security work, and learning how
languages work.

Honest maturity note: Xvn programs are pure Xvn, but today they run on
an interpreter whose runtime is Python-hosted (or a packaged binary of
it). They are not standalone native binaries yet — module 07 shows the
transpilation path and its current limits.

## Install

Full guide: [../INSTALL.md](../INSTALL.md). The short version — pick one:

```bash
# Native binary (no Python at all): download xvn-linux-x86_64 /
# xvn-windows-x86_64.exe / xvn-macos-arm64 from GitHub Releases, rename
# to xvn, put it on your PATH.

# One-line installer (single-file zipapp; needs Python 3.9+ present):
curl -fsSL https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.sh | sh
# Windows PowerShell:
#   irm https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.ps1 | iex

# Or: pipx install xvn-lang
```

Verify the installation — this is your first diagnostic habit:

```bash
xvn --version
xvn doctor        # runtime kind, XVN_HOME, registry, bundled library
```

No install? The browser editor at
[xvn-studio.vercel.app](https://xvn-studio.vercel.app) runs Xvn on phone
or desktop. The VS Code-compatible extension (Open VSX: **Xvn Studio**)
adds highlighting, auto-format and a Run button.

## Your first program

Save this as `hello.xvn`:

```xvn
let name = "Blxkhearted Xvn";
print("Hello, {name}!");
```

Run it:

```bash
xvn run hello.xvn     # explicit form
xvn hello.xvn         # same thing, shorter
```

Output:

```
Hello, Blxkhearted Xvn!
```

What just happened:

- `let name = "...";` creates a variable. Statements end with `;`.
- `"{name}"` is **string interpolation** — anything in braces is
  evaluated and spliced into the string.
- `print(...)` writes a line to the terminal.

Two more ways to run code:

```bash
xvn -e 'print("one-liner");'   # a single expression/statement
xvn repl                       # interactive: type, see, repeat
```

## Reading errors

Break the program on purpose — delete the closing quote and run again.
Xvn errors name the file, line and column and point a caret at the
problem. Reading that pointer calmly is 80% of debugging.

## Checkpoint

Run the module checkpoint and make it print *your* name:

```bash
xvn examples/learn/01-hello.xvn
```

```
Hello, Blxkhearted Xvn — welcome to Xvn!
step 1
step 2
step 3
```

## Exercises

1. Print your name, your city, and `7 * 6` in one interpolated line.
2. Use `xvn -e` to print the result of `100 / 4` without creating a file.
3. In the REPL, create `let age = 24;` then print `age + 1`. What happens
   if you type `age` alone?

<details><summary>Solutions</summary>

1. `print("Xvn, Warri, {7 * 6}");` → `Xvn, Warri, 42`
2. `xvn -e 'print(100 / 4);'` → `25`
3. `25`; typing `age` alone echoes its value in the REPL.

</details>

Next: [02 — Language fundamentals](02-fundamentals.md)
