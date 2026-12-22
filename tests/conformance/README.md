# Xvn conformance cases

One `.xvn` program per advertised feature, with a sibling `.expected`
file containing its exact stdout. The runner is
`tests/test_conformance.py`; the pass/fail matrix and known limits are
in `../../CONFORMANCE.md`.

Header directives (first lines of the `.xvn` file):

```xvn
// conformance: engines=interp,vm,selfhost,c
// conformance: expect-error=<stderr substring>   // error cases
```

- `interp` — tree-walking reference (`xvn file.xvn`)
- `vm` — bytecode VM (`xvn vm file.xvn`)
- `selfhost` — `selfhost/main.xvn` interpreting the case
- `c` — C transpiler output, compiled with `cc -O2` and run

To add a case: drop `cases/<area>/<name>.xvn` + `<name>.expected`, mark
every engine that should support it, and run
`python3 -m unittest tests.test_conformance`. If an engine cannot pass,
that is a finding: fix it, or record it under Known limits in
`CONFORMANCE.md` and leave the engine off with a comment why.
