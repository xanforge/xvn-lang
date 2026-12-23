"""Xvn package / dependency manager.

Manifest:  xvn.json       {"name","version","main","dependencies":{name: spec}}
Lockfile:  xvn.lock.json  exact versions + sha256 integrity of each package
Registry:  $XVN_REGISTRY (pathsep list) and ~/.xvn/registry/<name>/<version>/
Installed: ~/.xvn/lib/<name>/ (whole package, importable as
`import <name>;` via its xvn.json main; single-file lib/<name>.xvn
from older installs still resolves)

Version specs: "*", "1.2.3" exact, "^1.2.3", "~1.2.3", ">=1.0 <2.0",
"1.2.x". Installs resolve the highest satisfying version, recurse into
transitive dependencies, detect cycles, and write a lockfile so the same
install is reproducible. Packages may also be installed from a local
directory or .zip archive containing an xvn.json.
"""
import hashlib, json, os, re, shutil, zipfile
from .errors import XvnError

_PKG_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def home():
    return os.path.expanduser(os.environ.get("XVN_HOME", "~/.xvn"))


def registry_roots():
    roots = [os.path.expanduser(p) for p in
             os.environ.get("XVN_REGISTRY", "").split(os.pathsep) if p]
    roots.append(os.path.join(home(), "registry"))
    return roots


def check_part(value, what):
    """Names/versions become filesystem paths; reject separators and
    dot-segments so a crafted name/manifest cannot escape ~/.xvn."""
    if not isinstance(value, str) or not _PKG_PART.match(value) or ".." in value:
        raise XvnError(f"invalid package {what}: {value!r}")
    return value


# ---- versions ---------------------------------------------------------------
def parse_version(v):
    parts = str(v).strip().lstrip("v").split(".")
    nums = []
    for p in parts[:3]:
        m = re.match(r"^(\d+)", p)
        nums.append(int(m.group(1)) if m else 0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def satisfies(version, spec):
    spec = (spec or "*").strip()
    if spec in ("", "*", "latest"):
        return True
    v = parse_version(version)
    for clause in re.split(r"[,\s]+", spec):
        if not clause:
            continue
        if clause.endswith((".x", ".*")):
            base = clause[:-2].split(".")
            want = tuple(int(x) for x in base if x.isdigit())
            if v[:len(want)] != want:
                return False
            continue
        op, rest = "=", clause
        for cand in (">=", "<=", "!=", ">", "<", "=", "^", "~"):
            if clause.startswith(cand):
                op, rest = cand, clause[len(cand):]
                break
        t = parse_version(rest)
        if op == "=" and v != t: return False
        if op == "!=" and v == t: return False
        if op == ">" and not v > t: return False
        if op == ">=" and not v >= t: return False
        if op == "<" and not v < t: return False
        if op == "<=" and not v <= t: return False
        if op == "^":
            upper = (t[0] + 1, 0, 0) if t[0] else (0, t[1] + 1, 0)
            if not (t <= v < upper): return False
        if op == "~":
            if not (t <= v < (t[0], t[1] + 1, 0)): return False
    return True


def available(name):
    """All (version, dir) for name across registry roots, highest first."""
    check_part(name, "name")
    found = {}
    for root in registry_roots():
        base = os.path.join(root, name)
        if os.path.isdir(base):
            for ver in os.listdir(base):
                if os.path.isdir(os.path.join(base, ver)):
                    found.setdefault(ver, os.path.join(base, ver))
    return sorted(found.items(), key=lambda kv: parse_version(kv[0]), reverse=True)


def resolve(name, spec="*"):
    for ver, path in available(name):
        if satisfies(ver, spec):
            return ver, path
    raise XvnError(
        f"package '{name}' matching '{spec}' not in registry "
        f"(searched: {', '.join(registry_roots())}); publish it first "
        f"or install from a local path")


def _manifest(directory):
    path = os.path.join(directory, "xvn.json")
    if not os.path.exists(path):
        raise XvnError(f"no xvn.json in {directory} (run `xvn pkg init`)")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


# ---- init / publish ---------------------------------------------------------
def pkg_init(directory=".", name=None):
    manifest = {"name": name or os.path.basename(os.path.abspath(directory)),
                "version": "0.1.0", "main": "main.xvn", "dependencies": {}}
    check_part(manifest["name"], "name")
    path = os.path.join(directory, "xvn.json")
    if os.path.exists(path):
        return f"xvn.json already exists in {directory}"
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    main = os.path.join(directory, "main.xvn")
    if not os.path.exists(main):
        with open(main, "w", encoding="utf-8") as f:
            f.write(f'// {manifest["name"]} — by Blxkhearted Xvn\n'
                    f'print("hello from {manifest["name"]}");\n')
    return f"initialized {manifest['name']} (xvn.json + main.xvn)"


def pkg_publish(directory="."):
    manifest = _manifest(directory)
    name = check_part(manifest["name"], "name")
    version = check_part(manifest["version"], "version")
    dest = os.path.join(home(), "registry", name, version)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "dist")]
        for fn in files:
            if fn.endswith((".xvn", ".json", ".md")) and fn != "xvn.lock.json":
                src = os.path.join(root, fn)
                rel = os.path.relpath(src, directory)
                target = os.path.join(dest, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copy(src, target)
    return f"published {name}@{version} to local registry"


def _publish_local_path(path):
    """Install source is a directory or .zip with xvn.json: publish, return name."""
    if os.path.isdir(path):
        manifest = _manifest(path)
        pkg_publish(path)
        return manifest["name"], manifest["version"]
    if path.endswith(".zip") and os.path.isfile(path):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(path) as z:
                for member in z.namelist():
                    dest = os.path.normpath(os.path.join(tmp, member))
                    if not dest.startswith(os.path.normpath(tmp) + os.sep):
                        raise XvnError(f"unsafe path in archive: {member}")
                z.extractall(tmp)
            roots = [tmp] + [os.path.join(tmp, d) for d in os.listdir(tmp)
                             if os.path.isdir(os.path.join(tmp, d))]
            for root in roots:
                if os.path.exists(os.path.join(root, "xvn.json")):
                    manifest = _manifest(root)
                    pkg_publish(root)
                    return manifest["name"], manifest["version"]
        raise XvnError(f"no xvn.json found in {path}")
    raise XvnError(f"not a package directory or .zip: {path}")


# ---- install / lock ---------------------------------------------------------
def _install_one(name, spec, locked, stack, done):
    if name in stack:
        raise XvnError("dependency cycle: " + " -> ".join(stack + [name]))
    if name in done:
        return done[name]
    pin = locked.get(name, {}).get("version")
    version, src = resolve(name, pin if pin and satisfies(pin, spec) else spec)
    manifest = _manifest(src)
    main = os.path.normpath(str(manifest.get("main", "main.xvn")))
    if main.startswith("..") or os.path.isabs(main) or not main.endswith(".xvn"):
        raise XvnError(f"invalid package main file: {main!r}")
    if not os.path.isfile(os.path.join(src, main)):
        raise XvnError(f"package {name}@{version} main file not found: {main}")
    lib = os.path.join(home(), "lib")
    os.makedirs(lib, exist_ok=True)
    # Install the WHOLE package (multi-file .xvn source packages must keep
    # their relative imports working), not just the main file.
    target_dir = os.path.join(lib, name)
    if os.path.isdir(target_dir):
        shutil.rmtree(target_dir)
    legacy = os.path.join(lib, name + ".xvn")
    if os.path.exists(legacy):
        os.remove(legacy)
    shutil.copytree(src, target_dir)
    entry = {"version": version, "resolved": src,
             "integrity": _sha256(os.path.join(target_dir, main)),
             "dependencies": manifest.get("dependencies", {})}
    done[name] = entry
    for dep, dep_spec in sorted(entry["dependencies"].items()):
        _install_one(check_part(dep, "name"), dep_spec, locked,
                     stack + [name], done)
    return entry


def _write_lock(directory, packages):
    lock = {"lockfileVersion": 1, "packages": packages}
    with open(os.path.join(directory, "xvn.lock.json"), "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=2, sort_keys=True)
    return lock


def _read_lock(directory):
    path = os.path.join(directory, "xvn.lock.json")
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f).get("packages", {})
        except (ValueError, OSError):
            return {}
    return {}


def pkg_install(name=None, directory=".", update=False):
    """Install one package (name[@spec] or local path), or, with no name,
    every dependency declared in ./xvn.json. Writes xvn.lock.json."""
    directory = os.path.abspath(directory)
    manifest_path = os.path.join(directory, "xvn.json")
    manifest = _manifest(directory) if os.path.exists(manifest_path) else None
    locked = {} if update else _read_lock(directory)
    done, lines = {}, []

    if name and (os.path.isdir(name) or name.endswith(".zip")):
        pkg_name, version = _publish_local_path(name)
        name = f"{pkg_name}@{version}"
    if name:
        pkg_name, _, spec = name.partition("@")
        pkg_name = check_part(pkg_name, "name")
        spec = spec or "*"
        entry = _install_one(pkg_name, spec, locked, [], done)
        if manifest is not None:
            manifest.setdefault("dependencies", {})[pkg_name] = (
                spec if spec != "*" else "^" + entry["version"])
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2)
        lines.append(f"installed {pkg_name}@{entry['version']} -> import {pkg_name};")
    else:
        if manifest is None:
            raise XvnError("no xvn.json here and no package named "
                           "(run `xvn pkg init` or `xvn pkg install <name>`)")
        deps = manifest.get("dependencies", {})
        if not deps:
            return "no dependencies declared in xvn.json"
        for dep, spec in sorted(deps.items()):
            entry = _install_one(check_part(dep, "name"), spec, locked, [], done)
            lines.append(f"installed {dep}@{entry['version']} -> import {dep};")
    merged = dict(_read_lock(directory))
    merged.update(done)
    _write_lock(directory, merged)
    extra = len(done) - len(lines)
    if extra > 0:
        lines.append(f"(+{extra} transitive dependenc{'y' if extra == 1 else 'ies'})")
    lines.append("lockfile: xvn.lock.json")
    return "\n".join(lines)


def pkg_add(name, directory="."):
    return pkg_install(name, directory)


def pkg_update(name=None, directory="."):
    directory = os.path.abspath(directory)
    manifest = _manifest(directory)
    if name:
        spec = manifest.get("dependencies", {}).get(name, "*")
        return pkg_install(f"{name}@{spec}", directory, update=True)
    return pkg_install(None, directory, update=True)


def pkg_remove(name, directory="."):
    check_part(name, "name")
    directory = os.path.abspath(directory)
    lib_file = os.path.join(home(), "lib", name + ".xvn")
    if os.path.exists(lib_file):
        os.remove(lib_file)
    lib_dir = os.path.join(home(), "lib", name)
    if os.path.isdir(lib_dir):
        shutil.rmtree(lib_dir)
    manifest_path = os.path.join(directory, "xvn.json")
    if os.path.exists(manifest_path):
        manifest = _manifest(directory)
        manifest.get("dependencies", {}).pop(name, None)
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
    locked = _read_lock(directory)
    if locked.pop(name, None) is not None:
        _write_lock(directory, locked)
    return f"removed {name}"


def pkg_list(directory="."):
    registry = []
    seen = set()
    for root in registry_roots():
        if os.path.isdir(root):
            for name in sorted(os.listdir(root)):
                base = os.path.join(root, name)
                if os.path.isdir(base):
                    for version in sorted(os.listdir(base),
                                           key=parse_version):
                        key = f"{name}@{version}"
                        if key not in seen:
                            seen.add(key)
                            registry.append(key)
    lib = os.path.join(home(), "lib")
    locked = _read_lock(os.path.abspath(directory))
    installed = []
    if os.path.isdir(lib):
        for fn in sorted(os.listdir(lib)):
            full = os.path.join(lib, fn)
            if fn.endswith(".xvn"):
                name = fn[:-4]
            elif os.path.isdir(full) and os.path.exists(
                    os.path.join(full, "xvn.json")):
                name = fn
            else:
                continue
            ver = locked.get(name, {}).get("version")
            installed.append(f"{name}@{ver}" if ver else name)
    return {"registry": registry, "installed": installed}
