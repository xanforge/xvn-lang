# Installing Xvn

Xvn programs should just run. Pick one route — none of them asks you to
configure the Python implementation, set `PYTHONPATH`, or clone the repo.

## 1. Native binary (no Python at all)
Download from [GitHub Releases](https://github.com/xanforge/xvn-lang/releases):
`xvn-linux-x86_64`, `xvn-windows-x86_64.exe`, or `xvn-macos-arm64`.
Rename to `xvn` (`xvn.exe`), put it on your `PATH`, then:

```bash
xvn --version
xvn doctor
xvn hello.xvn
```

## 2. One-line installer (zipapp)
Needs only Python 3.9+ already on the machine — the installer checks,
downloads the single-file `xvn.pyz`, and creates the `xvn` launcher.
No sudo/admin, no pip.

```bash
# Linux / macOS
curl -fsSL https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.sh | sh
```
```powershell
# Windows PowerShell
irm https://raw.githubusercontent.com/xanforge/xvn-lang/main/install.ps1 | iex
```

Pin a version: `XVN_VERSION=v2.1.0` (env var). Install elsewhere:
`XVN_INSTALL_DIR=/some/dir`.

## 3. Bundle (.tar.gz / .zip)
`xvn-<version>.tar.gz` contains `xvn.pyz`, both installers, examples,
docs and the self-hosted sources. Unpack, run `./install.sh`
(or `.\install.ps1`), or run the zipapp directly: `./xvn.pyz hello.xvn`.

## 4. pip / pipx
```bash
pipx install xvn-lang     # isolated, provides `xvn`
pip install xvn-lang      # or into your environment
```
(Until the PyPI release is published, install the wheel from the
GitHub release: `pip install ./xvn_lang-2.1.0-py3-none-any.whl`.)

## Verify your download
Every release ships `SHA256SUMS`:

```bash
sha256sum -c SHA256SUMS
xvn doctor    # runtime kind, XVN_HOME, registry, bundled library check
```

## Dependencies for your own projects
```bash
xvn init myapp            # xvn.json + main.xvn
xvn pkg install somelib   # resolves versions, transitive deps, lockfile
xvn pkg install           # reproduce from xvn.json + xvn.lock.json
xvn pkg update            # newest versions allowed by your specs
xvn pkg remove somelib
```
Specs in `xvn.json`: `"^1.2.0"`, `"~1.2.0"`, `">=1.0 <2.0"`, `"1.2.x"`,
exact `"1.2.3"`, `"*"`. Packages resolve from `$XVN_REGISTRY` and
`~/.xvn/registry`; a local directory or `.zip` with an `xvn.json` can be
installed directly (`xvn pkg install ./somelib`). Installed packages are
importable: `import somelib;`. Multi-file source packages install whole
(to `$XVN_HOME/lib/somelib/`), so relative imports between their `.xvn`
files keep working with no Python-specific changes. `xvn.lock.json` pins exact versions with
sha256 integrity so installs are reproducible.

## Honest limits
The zipapp still needs a Python 3.9+ interpreter present (it packages
Xvn, not Python); the native binaries remove even that. The package
registry is local/filesystem-based until a hosted registry exists — the
manifest, resolver and lockfile formats are the hosted-ready part.
