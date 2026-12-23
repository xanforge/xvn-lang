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


# ---- package manager (implementation: xvn_lang/pkg.py) ----------------------
from .pkg import (pkg_init, pkg_publish, pkg_list, pkg_install, pkg_add,
                  pkg_remove, pkg_update)  # noqa: F401
from .pkg import check_part as _check_pkg_part  # noqa: F401  (audit-test compat)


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
