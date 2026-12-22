"""Xvn developer tools: formatter, linter, package manager, debugger, profiler."""
import json, os, re, shutil
from .parser import parse
from . import ast_nodes as A
from .errors import XvnError


# ---- formatter -------------------------------------------------------------
def format_source(source):
    """Expand one-liners, reindent by brace depth, normalize spacing."""
    expanded = _expand(source)
    out, depth = [], 0
    for raw in expanded.splitlines():
        line = raw.strip()
        if not line:
            continue
        code = _strip_strings(line)
        dedent = 1 if code.startswith("}") else 0
        out.append("  " * max(depth - dedent, 0) + _space(line))
        depth += code.count("{") - code.count("}")
        if depth < 0: depth = 0
    cleaned = []
    for line in out:
        if line == "" and cleaned and cleaned[-1].strip() == "}": continue
        if line.strip().startswith("}") and cleaned and cleaned[-1] == "": cleaned.pop()
        cleaned.append(line)
    while cleaned and cleaned[-1] == "": cleaned.pop()
    return "\n".join(cleaned) + "\n"


def _expand(source):
    out, i, n = [], 0, len(source)
    while i < n:
        ch = source[i]
        if ch == '"':
            j = i + 1
            while j < n and source[j] != '"':
                if source[j] == "\\": j += 1
                j += 1
            out.append(source[i:j+1]); i = j + 1; continue
        if source.startswith("//", i):
            j = source.find("\n", i)
            if j == -1: j = n
            out.append(source[i:j]); i = j; continue
        if ch == "{":
            out.append("{\n"); i += 1; continue
        if ch == "}":
            out.append("\n}\n"); i += 1; continue
        if ch == ";":
            out.append(";\n"); i += 1; continue
        out.append(ch); i += 1
    # rejoin "} else {" / "} catch" patterns
    text = "".join(out)
    text = re.sub(r"}\s*\n\s*(else|catch)\b", r"} \1", text)
    text = re.sub(r"\{\s*\n\s*}", "{}", text)
    return text


def _strip_strings(line):
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', re.sub(r"//.*$", "", line))


def _space(line):
    # normalize around operators outside strings (simple, safe subset)
    parts = re.split(r'("(?:\\.|[^"\\])*")', line)
    for i, part in enumerate(parts):
        if i % 2 == 0:
            part = re.sub(r"\s*([=<>!]=|==|!=|&&|\|\||\+=|-=|\*=|/=|=>|\|>)\s*", r" \1 ", part)
            part = re.sub(r"(?<![=<>!+\-*/])=(?![=>])", " = ", part)
            part = re.sub(r"\s{2,}", " ", part)
            part = re.sub(r",\s*", ", ", part)
            part = re.sub(r"\(\s+", "(", part)
            part = re.sub(r"\s+\)", ")", part)
            part = re.sub(r"\)\{", ") {", part)
            part = re.sub(r"\b(else|catch)\{", r"\1 {", part)
            part = re.sub(r"\s{2,}", " ", part)
            parts[i] = part
    return "".join(parts).strip()


# ---- linter ----------------------------------------------------------------
def lint_source(source, filename="<xvn>"):
    warnings = []
    try:
        program = parse(source, filename)
    except XvnError as e:
        return [f"{filename}:{e.line}:{e.col}: error: {e.message}"]
    declared, used = {}, set()
    def walk(node):
        if isinstance(node, (A.Let, A.FnDecl, A.ClassDecl)):
            declared[node.name] = node
        if isinstance(node, A.Var):
            used.add(node.name)
        if isinstance(node, list):
            # unreachable code after return/break/continue
            for i, stmt in enumerate(node[:-1]):
                if isinstance(stmt, (A.Return, A.Break, A.Continue)):
                    warnings.append(f"{filename}:{node[i+1].line}: warning: unreachable code")
            for item in node: walk(item)
            return
        if isinstance(node, A.Node):
            for v in vars(node).values(): walk(v)
    walk(program.body)
    for name, node in declared.items():
        if name not in used and not name.startswith("_"):
            warnings.append(f"{filename}:{node.line}: warning: '{name}' declared but never used")
    for i, line in enumerate(source.splitlines(), 1):
        if len(line) > 100:
            warnings.append(f"{filename}:{i}: warning: line longer than 100 chars")
        if "\t" in line:
            warnings.append(f"{filename}:{i}: warning: tab character (use spaces)")
    return warnings


# ---- package manager --------------------------------------------------------
# Local registry: ~/.xvn/registry/<name>/<version>/ with xvn.json + .xvn files.
# Installed packages land in ~/.xvn/lib/<name>.xvn (importable) — skeleton
# until a hosted registry exists; publish = copy into the local registry.
def _home():
    return os.path.expanduser(os.environ.get("XVN_HOME", "~/.xvn"))


_PKG_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

def _check_pkg_part(value, what):
    """Package names/versions become filesystem paths under ~/.xvn;
    reject separators and dot-segments so a crafted name or manifest
    cannot read/write outside the registry/lib directories."""
    if not isinstance(value, str) or not _PKG_PART.match(value) or ".." in value:
        raise XvnError(f"invalid package {what}: {value!r}")
    return value


def pkg_init(directory=".", name=None):
    manifest = {"name": name or os.path.basename(os.path.abspath(directory)),
                "version": "0.1.0", "main": "main.xvn", "dependencies": {}}
    path = os.path.join(directory, "xvn.json")
    if os.path.exists(path): return f"xvn.json already exists in {directory}"
    with open(path, "w", encoding="utf-8") as f: json.dump(manifest, f, indent=2)
    main = os.path.join(directory, "main.xvn")
    if not os.path.exists(main):
        with open(main, "w", encoding="utf-8") as f:
            f.write(f'// {manifest["name"]} — by Blxkhearted Xvn\nprint("hello from {manifest["name"]}");\n')
    return f"initialized {manifest['name']} (xvn.json + main.xvn)"


def pkg_publish(directory="."):
    with open(os.path.join(directory, "xvn.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    dest = os.path.join(_home(), "registry",
                        _check_pkg_part(manifest["name"], "name"),
                        _check_pkg_part(manifest["version"], "version"))
    os.makedirs(dest, exist_ok=True)
    for name in os.listdir(directory):
        if name.endswith((".xvn", ".json", ".md")):
            shutil.copy(os.path.join(directory, name), os.path.join(dest, name))
    return f"published {manifest['name']}@{manifest['version']} to local registry"


def pkg_list():
    reg = os.path.join(_home(), "registry")
    out = []
    if os.path.isdir(reg):
        for name in sorted(os.listdir(reg)):
            for version in sorted(os.listdir(os.path.join(reg, name))):
                out.append(f"{name}@{version}")
    lib = os.path.join(_home(), "lib")
    installed = sorted(f[:-4] for f in os.listdir(lib) if f.endswith(".xvn")) if os.path.isdir(lib) else []
    return {"registry": out, "installed": installed}


def pkg_install(name, directory="."):
    _check_pkg_part(name, "name")
    reg = os.path.join(_home(), "registry", name)
    if not os.path.isdir(reg):
        raise XvnError(f"package '{name}' not in local registry (publish it first, or check the name)")
    version = _check_pkg_part(sorted(os.listdir(reg))[-1], "version")
    src = os.path.join(reg, version)
    with open(os.path.join(src, "xvn.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    lib = os.path.join(_home(), "lib"); os.makedirs(lib, exist_ok=True)
    main = os.path.basename(str(manifest.get("main", "main.xvn")))
    if not main.endswith(".xvn"):
        raise XvnError(f"invalid package main file: {main!r}")
    shutil.copy(os.path.join(src, main), os.path.join(lib, name + ".xvn"))
    # record dependency in ./xvn.json if present
    local = os.path.join(directory, "xvn.json")
    if os.path.exists(local):
        with open(local, encoding="utf-8") as f: mine = json.load(f)
        mine.setdefault("dependencies", {})[name] = version
        with open(local, "w", encoding="utf-8") as f: json.dump(mine, f, indent=2)
    return f"installed {name}@{version} -> import {name};"


def pkg_add(name, directory="."):
    return pkg_install(name, directory)


# ---- debugger-lite + profiler ----------------------------------------------
def debug_run(path, script_args=(), out=print):
    """Line tracer: prints each statement as it executes (step-through log)."""
    from .interpreter import Interpreter
    with open(path, encoding="utf-8") as f: source = f.read()
    lines = source.splitlines()
    interp = Interpreter(source, path, base_dir=os.path.dirname(os.path.abspath(path)))
    interp._script_args = list(script_args)
    seen = set()
    def trace(node):
        key = (node.line, type(node).__name__)
        if key in seen: return
        seen.add(key)
        text = lines[node.line - 1].strip() if 1 <= node.line <= len(lines) else ""
        out(f"  {path}:{node.line}: {text}")
    interp.trace_fn = trace
    interp.run(parse(source, path))
    return interp


def profile_run(path, script_args=(), out=print):
    from .interpreter import Interpreter
    with open(path, encoding="utf-8") as f: source = f.read()
    interp = Interpreter(source, path, base_dir=os.path.dirname(os.path.abspath(path)))
    interp._script_args = list(script_args)
    interp.run(parse(source, path))
    out(f"{'function':<24} {'calls':>8} {'seconds':>10}")
    for name, (calls, secs) in sorted(interp.profile.items(), key=lambda kv: -kv[1][1]):
        out(f"{name:<24} {calls:>8} {secs:>10.4f}")
    return interp
