# Xvn

**Xvn** is a programming language by **Blxkhearted Xvn**. Files end in `.xvn`.
Clean syntax, closures, classes, pattern matching, pipes — built for scripts,
automation, trading tools and learning how languages work under the hood.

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
xvn check file.xvn       # parse/lint only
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

Builtins: `print len type str int float bool input range assert abs min max sum
sorted reversed enumerate zip map filter keys values json_parse json_stringify
read_file write_file now sleep random_int random_float http_get`
Modules: `math json time random fs http`. Methods on strings/lists/maps:
`.upper() .split() .push() .map() .filter() .sort() .keys()` and more.

See [docs/SPEC.md](docs/SPEC.md) for the grammar and
[docs/TUTORIAL.md](docs/TUTORIAL.md) to learn it. Examples in `examples/`
(hello, fib, fizzbuzz, classes, todo, SEV calculator, memecoin ladder).
VSCode highlighting in `vscode-xvn/`.

## Tests
```bash
python3 -m unittest discover -s tests
```

MIT License. By Blxkhearted Xvn.

## Compiler stages
- **Stage 1 — Bytecode VM** (`xvn_lang/bytecode.py`): stack VM, numbered local
  slots, closures via upvalues, disassembler (`xvn dis file.xvn`, run with
  `xvn vm file.xvn`). Subset: variables, lists/maps, control flow, functions/
  closures/recursion, methods, interpolation, type annotations
  (`let x: int = 5;`, `fn add(a: int) -> int`) checked at runtime. Classes,
  try/catch, match, import remain tree-walker features (honest CompileError).
- **Stage 2 — Self-hosted compiler** (`selfhost/compiler.xvn`): lexer/parser/
  codegen in Xvn emitting symbolic bytecode:
  `xvn selfhost/compile_main.xvn examples/fib.xvn`
- **Stage 3 — C transpiler** (`xvn_lang/ctranspile.py`, `xvn c file.xvn`):
  int subset (functions, recursion, loops, print) to C; compile with `cc -O2`.
- Benchmark fib(25), this machine: tree-walker 2.39s, VM 1.45s, C ~0.001s
  (`python3 benchmarks/bench.py`).
