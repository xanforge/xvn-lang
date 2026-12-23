# Xvn Tutorial
1. Hello: `print("hello");` — save as `hi.xvn`, run `xvn hi.xvn`.
2. Variables: `let score = 10; score += 5; print("score {score}");`
3. Decisions: `if (score >= 10) { print("pass"); } else { print("retry"); }`
4. Loops: `for i in range(5) { print(i); }` and `while (x < 3) { x += 1; }`
5. Functions: `fn square(x) { return x * x; } print(square(9));`
   Anonymous + closures: `let inc = fn(x) { return x + 1; };`
6. Lists/maps: `let xs = [3,1,2]; print(xs.sort()); let user = {name: "Xvn"}; print(user.name);`
7. Classes: define `class`, `init`, methods, `extends`, `super`.
8. Errors: wrap risky code in `try/catch`, `throw` your own values.
9. Modules: `import math; print(math.sqrt(81));` or your own `.xvn` files.
10. Style: `match` for branching on values, `|>` pipes for data flow.
Next: read the examples, then build something — a calculator, a todo app, a bot.

## Beyond the basics (v2)
11. Stdlib: `import crypto; print(crypto.sha256("abc"));` plus regex, csv,
    sqlite, bytes, struct, os, sys, thread, net, dns.
12. Networking: `net.connect`, `net.http_get`, `net.http_serve`, `dns.lookup`.
13. Pentesting (authorized targets only): `import pentest;`
    `pentest.authorize(true); pentest.scan_common("127.0.0.1");`
    Tools in `examples/pentest/`.
14. Tooling: `xvn fmt|lint|debug|profile file.xvn`, `xvn pkg init|publish|install`.
15. Engines: `xvn vm file.xvn` (bytecode), `xvn dis file.xvn`, `xvn c file.xvn`.
Full owner course: [CURRICULUM.md](CURRICULUM.md) — basics to master.
Structured roadmap with exercises + runnable checkpoints:
[learn/README.md](learn/README.md) — modules 01–07, from Meet Xvn to
security tools (authorized labs) and the bytecode VM / C transpiler.
