# Xvn security boundaries

Plain statement of what Xvn does and does not protect against. This is
engineering documentation from the project's own audit
([AUDIT-2026-12-22.md](AUDIT-2026-12-22.md)), not an independent security
certification.

## Default execution is not a sandbox

`xvn file.xvn` runs with your full user privileges — filesystem, network,
environment, sqlite, sockets — the same as Python or Node.
**Never run untrusted `.xvn` code that way.** The language ships
pentesting and networking capabilities on purpose; they are features for
the owner's authorized work, and they are exactly why untrusted programs
must not be treated as isolated.

## Running untrusted code

```bash
xvn run --sandbox file.xvn             # capability sandbox
xvn run --isolated --timeout 5 file.xvn
xvn vm --sandbox file.xvn              # same policy on the bytecode VM
```

- `--sandbox` denies fs/file/os/sys/net/dns/http/sqlite/thread imports,
  `read_file`/`write_file`/`http_get`/`input`, and file imports. Allowed:
  math/string/random/json/time/crypto/bytes/struct/regex/csv.
- Resource caps apply in sandbox mode: step and time limits,
  string/list/map allocation caps, integer-size cap (e.g. `10**1000000`
  is rejected instantly), output cap, regex ReDoS guard.
  `--timeout`/`--max-steps` can also bound normal runs.
- `--isolated` runs the sandbox in a subprocess with POSIX rlimits
  (CPU, memory, file size, open files) plus a wall-clock kill.

**Honest limit:** `--sandbox` is in-process capability restriction, not OS
isolation. `--isolated` adds process + rlimit isolation but is still not a
container/VM. Run truly hostile code inside a container or VM.

## Package manager

`xvn pkg` uses a local registry (`~/.xvn/registry` → `~/.xvn/lib`).
Path-traversal in package names/paths is rejected (audit fix, regression
tested). There is no hosted registry, signing, or provenance verification
yet — only install packages you trust, same as running their code.

## Pentest stdlib

`lib/pentest.xvn` refuses to run until `pentest.authorize(true)` is called
and the example tools require `--authorized`. That guard is a speed bump
against accidents, not a legal control: only test systems you own or are
explicitly authorized to test.

## Reporting

Security issues: open an issue at
<https://github.com/xanforge/xvn-lang/issues> (or contact via the official
hub, <https://alien-season.vercel.app/links>). Please include a minimal
`.xvn` reproducer and the engine used (interp/vm/selfhost/c).
