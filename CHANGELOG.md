# Changelog

## 2.1.0 — 2026-12-23
Independently distributable Xvn: users no longer configure Python.
- Single-file `xvn.pyz` zipapp + tar/zip bundles + `SHA256SUMS` +
  release manifest, built by `tools/build_dist.py`.
- `install.sh` / `install.ps1` one-line installers (no sudo/pip/PYTHONPATH).
- Native binaries via PyInstaller (`xvn.spec`) built per-OS in the
  GitHub release workflow (Linux/Windows/macOS) on `v*` tags.
- Dependency management: semver specs (`^ ~ >= < 1.2.x` exact `*`),
  highest-satisfying resolution, transitive deps, cycle detection,
  `xvn.lock.json` with sha256 integrity, `pkg install` (from manifest),
  `pkg update`, `pkg remove`, install from local dir/.zip,
  `$XVN_REGISTRY` search path.
- CLI: `xvn doctor`, `xvn init`, `xvn -e "<code>"`, `xvn -` (stdin),
  unknown-command suggestions.
- Bundled `pentest` library now loads from inside zipapp/frozen binaries;
  `--isolated` re-invokes correctly in all three runtime kinds.
- Wheel metadata: URLs, classifiers, keywords; `MANIFEST.in`.

## 2.0.0 — 2026-12-22
Full language: bytecode VM, classes/super, match/pipe, try/catch,
net/dns/crypto/sqlite/thread stdlib, pentest library, formatter/linter/
package skeleton/debugger/profiler, self-hosted interpreter, C transpiler.
