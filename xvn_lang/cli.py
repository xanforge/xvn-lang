import os, sys
sys.setrecursionlimit(20000)
from . import __version__
from .errors import XvnError, ThrowSignal
from .interpreter import Interpreter, stringify
from .parser import parse

USAGE = """Xvn — programming language by Blxkhearted Xvn
Usage:
  xvn <file.xvn>        run a program
  xvn run <file.xvn>    run a program
  xvn run --sandbox [--timeout S] [--max-steps N] <file.xvn>
                        capability sandbox: no fs/net/os/file imports,
                        step/time/allocation/output caps
  xvn run --isolated [--timeout S] <file.xvn>
                        sandbox in a subprocess with POSIX rlimits +
                        wall-clock kill (use for untrusted code)
  xvn repl              interactive REPL
  xvn check <file.xvn>  parse/lint only
  xvn vm [--sandbox] <file.xvn>  run on bytecode VM (full language)
  xvn dis <file.xvn>    disassemble bytecode
  xvn c <file.xvn>      transpile subset to C (stdout)
  xvn fmt <file.xvn>    format in place (--check to verify only)
  xvn lint <file.xvn>   lint warnings
  xvn debug <file.xvn>  line-trace debugger-lite
  xvn profile <file.xvn> function call profiler
  xvn pkg init [name]   create xvn.json + main.xvn
  xvn pkg install       install deps from xvn.json (writes xvn.lock.json)
  xvn pkg install <name>[@spec]|<path>|<archive.zip>
                        add + install a package (specs: ^1.2.0 ~1.2.0
                        >=1.0 <2.0 1.2.x exact); transitive deps included
  xvn pkg update [name] re-resolve to newest satisfying versions
  xvn pkg remove <name> uninstall + drop from xvn.json/lockfile
  xvn pkg publish       publish this package to the local registry
  xvn pkg list          registry + installed packages
  xvn init [name]       alias for pkg init
  xvn doctor            check this installation (runtime, home, registry)
  xvn -e "<code>"       run a one-liner
  xvn -                 run a program from stdin
  xvn --version         show version
  xvn --help            this help"""

class _FlagError(Exception):
    pass

def _parse_run_flags(args):
    sandbox = isolated = False; timeout = None; max_steps = None; rest = []
    i = 0
    while i < len(args):
        a = args[i]
        # Flags are only parsed before the program file; everything after
        # it belongs to the script (so `xvn tool.xvn --authorized` and
        # script args like --timeout reach the program untouched).
        if rest:
            rest.append(a); i += 1; continue
        if a == "--sandbox": sandbox = True
        elif a == "--isolated": isolated = True; sandbox = True
        elif a == "--timeout" or a.startswith("--timeout="):
            raw = a.split("=", 1)[1] if "=" in a else (args[i+1] if i+1 < len(args) else None)
            if raw is None: raise _FlagError("--timeout needs a value (seconds)")
            if "=" not in a: i += 1
            try: timeout = float(raw)
            except ValueError: raise _FlagError(f"--timeout must be a number, got {raw!r}")
            if timeout <= 0: raise _FlagError("--timeout must be > 0")
        elif a == "--max-steps" or a.startswith("--max-steps="):
            raw = a.split("=", 1)[1] if "=" in a else (args[i+1] if i+1 < len(args) else None)
            if raw is None: raise _FlagError("--max-steps needs a value")
            if "=" not in a: i += 1
            try: max_steps = int(raw)
            except ValueError: raise _FlagError(f"--max-steps must be an integer, got {raw!r}")
            if max_steps <= 0: raise _FlagError("--max-steps must be > 0")
        elif a.startswith("--") and a != "--":
            raise _FlagError(f"unknown flag {a!r} (try xvn --help)")
        else: rest.append(a)
        i += 1
    return sandbox, isolated, timeout, max_steps, rest

def _throw_text(e):
    v = e.value
    msg = getattr(v, "fields", {}).get("message") if hasattr(v, "fields") else None
    return stringify(msg) if msg is not None else stringify(v)

def _read_source(path):
    """Read a .xvn file; return (source, None) or (None, exit_code)."""
    if not os.path.exists(path):
        print(f"xvn: file not found: {path}", file=sys.stderr); return None, 1
    if os.path.isdir(path):
        print(f"xvn: {path} is a directory, not a .xvn file", file=sys.stderr); return None, 1
    try:
        with open(path, encoding="utf-8") as f: return f.read(), None
    except UnicodeDecodeError:
        print(f"xvn: {path} is not valid UTF-8 text (binary file?)", file=sys.stderr); return None, 1
    except OSError as e:
        print(f"xvn: cannot read {path}: {e}", file=sys.stderr); return None, 1

def _limits(sandbox, timeout, max_steps):
    from .limits import Limits
    if sandbox:
        lim = Limits.sandbox(timeout=timeout if timeout is not None else 5.0,
                             max_steps=max_steps if max_steps is not None else 2_000_000)
    else:
        lim = Limits(timeout=timeout or 0.0, max_steps=max_steps or 0)
    return lim

def run_isolated(path, timeout=5.0, max_steps=None):
    """Subprocess + rlimits + kill. POSIX rlimits best-effort."""
    import subprocess
    main_file = getattr(sys.modules.get("__main__"), "__file__", "") or ""
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "run", "--sandbox", "--timeout", str(timeout)]
    elif ".pyz" in main_file or ".zip" in main_file:
        archive = main_file.split(".pyz")[0] + ".pyz" if ".pyz" in main_file \
            else main_file.split(".zip")[0] + ".zip"
        cmd = [sys.executable, archive, "run", "--sandbox",
               "--timeout", str(timeout)]
    else:
        cmd = [sys.executable, "-m", "xvn_lang", "run", "--sandbox",
               "--timeout", str(timeout)]
    if max_steps: cmd += ["--max-steps", str(max_steps)]
    cmd.append(path)
    def _preexec():
        try:
            import resource
            cpu = max(1, int(timeout) + 1)
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            mem = 512 * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
            resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))
            resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        except Exception:
            pass
    env = {k: v for k, v in os.environ.items() if k != "XVN_ALLOW_EXEC"}
    try:
        r = subprocess.run(cmd, timeout=timeout + 5, env=env,
                           preexec_fn=_preexec if os.name == "posix" else None)
        return r.returncode
    except subprocess.TimeoutExpired:
        print(f"{path}: error: resource limit: isolated timeout exceeded", file=sys.stderr)
        return 1

def run_file(path, script_args=(), sandbox=False, limits=None):
    source, err = _read_source(path)
    if err is not None: return err
    interp = Interpreter(source, path, base_dir=os.path.dirname(os.path.abspath(path)), sandbox=sandbox, limits=limits)
    interp._script_args = list(script_args)
    interp.gov.import_stack = [(os.path.realpath(path), path)]
    try:
        interp.run(parse(source, path)); return 0
    except ThrowSignal as e:
        print(f"{getattr(e, 'filename', path)}:{e.line}:{e.col}: uncaught throw: {_throw_text(e)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1
    except RecursionError:
        print(f"{path}: error: maximum recursion depth exceeded", file=sys.stderr); return 1

def check_file(path):
    source, err = _read_source(path)
    if err is not None: return err
    try:
        parse(source, path); print(f"{path}: OK"); return 0
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1

def repl():
    print(f"Xvn {__version__} — by Blxkhearted Xvn. Type 'exit' to quit.")
    interp = Interpreter("", "<repl>")
    buf = ""
    while True:
        try: line = input("xvn> " if not buf else "...> ")
        except (EOFError, KeyboardInterrupt): print(); break
        if not buf and line.strip() in ("exit","quit"): break
        buf = (buf + "\n" + line) if buf else line
        if buf.count("{") > buf.count("}"): continue
        source, buf = buf, ""
        if not source.strip(): continue
        try:
            interp.source = source
            result = interp.run(parse(source, "<repl>"))
            if result is not None: print(stringify(result))
        except ThrowSignal as e: print(f"uncaught throw: {stringify(e.value)}")
        except XvnError as e: print(e.format())
    return 0

def doctor():
    import platform
    from . import pkg as _pkg
    home = _pkg.home()
    lib = os.path.join(home, "lib")
    installed = []
    if os.path.isdir(lib):
        for f in sorted(os.listdir(lib)):
            if f.endswith(".xvn"): installed.append(f[:-4])
            elif os.path.isdir(os.path.join(lib, f)): installed.append(f)
    try:
        import pkgutil
        bundled = pkgutil.get_data(__package__, "lib/pentest.xvn") is not None
    except Exception:
        bundled = False
    frozen = bool(getattr(sys, "frozen", False))
    main_file = getattr(sys.modules.get("__main__"), "__file__", "") or ""
    kind = ("native binary" if frozen else
            "zipapp" if (".pyz" in main_file or ".zip" in main_file) else "python package")
    print(f"Xvn {__version__} ({kind}) — by Blxkhearted Xvn")
    print(f"platform: {platform.system()} {platform.machine()} / Python {platform.python_version()}")
    print(f"executable: {sys.executable}")
    print(f"XVN_HOME: {home} ({'exists' if os.path.isdir(home) else 'will be created on first pkg install'})")
    print(f"registry: {', '.join(_pkg.registry_roots())}")
    print(f"installed packages: {', '.join(sorted(installed)) or '(none)'}")
    print(f"bundled pentest library: {'ok' if bundled else 'MISSING'}")
    print("doctor: OK" if bundled else "doctor: problems found")
    return 0 if bundled else 1


def run_code(source, script_args=()):
    interp = Interpreter(source, "<eval>")
    interp._script_args = list(script_args)
    try:
        interp.run(parse(source, "<eval>")); return 0
    except ThrowSignal as e:
        print(f"uncaught throw: {_throw_text(e)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1
    except RecursionError:
        print("error: maximum recursion depth exceeded", file=sys.stderr); return 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "repl": return repl()
    if argv[0] in ("--version","-v","version"): print(f"Xvn {__version__}"); return 0
    if argv[0] in ("--help","-h","help"): print(USAGE); return 0
    if argv[0] in ("run", "sandbox"):
        args = argv[1:]
        if argv[0] == "sandbox": args = ["--sandbox"] + args
        try:
            sandbox, isolated, timeout, max_steps, rest = _parse_run_flags(args)
        except _FlagError as e:
            print(f"xvn: {e}", file=sys.stderr); return 2
        if not rest: print(USAGE, file=sys.stderr); return 2
        if isolated:
            return run_isolated(rest[0], timeout if timeout is not None else 5.0, max_steps)
        return run_file(rest[0], rest[1:], sandbox=sandbox,
                        limits=_limits(sandbox, timeout, max_steps))
    if argv[0] in ("vm","dis","c"):
        try:
            sandbox, isolated, timeout, max_steps, rest = _parse_run_flags(argv[1:])
        except _FlagError as e:
            print(f"xvn: {e}", file=sys.stderr); return 2
        if not rest: print(USAGE, file=sys.stderr); return 2
        return run_stage(argv[0], rest[0], sandbox=sandbox,
                         limits=_limits(sandbox, timeout, max_steps),
                         script_args=rest[1:])
    if argv[0] == "check":
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return check_file(argv[1])
    if argv[0] in ("fmt", "lint", "debug", "profile", "pkg"):
        return run_tool(argv[0], argv[1:])
    if argv[0] == "doctor": return doctor()
    if argv[0] == "init": return run_tool("pkg", ["init"] + argv[1:])
    if argv[0] in ("-e", "--eval"):
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return run_code(argv[1], argv[2:])
    if argv[0] == "-": return run_code(sys.stdin.read(), argv[1:])
    if not argv[0].endswith(".xvn") and "/" not in argv[0] and "\\" not in argv[0]:
        import difflib
        known = ["run", "repl", "check", "vm", "dis", "fmt", "lint", "debug",
                 "profile", "pkg", "init", "doctor", "help", "version"]
        near = difflib.get_close_matches(argv[0], known, n=1)
        if near:
            print(f"xvn: unknown command '{argv[0]}' — did you mean '{near[0]}'?",
                  file=sys.stderr); return 2
    return run_file(argv[0], argv[1:])

if __name__ == "__main__":
    sys.exit(main())


def run_stage(mode, path, sandbox=False, limits=None, script_args=()):
    source, err = _read_source(path)
    if err is not None: return err
    try:
        program = parse(source, path)
        if mode == "c":
            from .ctranspile import transpile
            print(transpile(program)); return 0
        from .bytecode import compile_program, disassemble, VM
        code = compile_program(program)
        if mode == "dis":
            print(disassemble(code)); return 0
        vm = VM(sandbox=sandbox, limits=limits,
                base_dir=os.path.dirname(os.path.abspath(path)))
        vm.host._script_args = list(script_args)
        vm.host.gov.import_stack = [(os.path.realpath(path), path)]
        vm.run(code); return 0
    except ThrowSignal as e:
        print(f"uncaught throw: {_throw_text(e)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1


def run_tool(mode, args):
    from . import tools
    try:
        if mode == "pkg":
            if not args: print(USAGE, file=sys.stderr); return 2
            cmd = args[0]
            if cmd == "init": print(tools.pkg_init(".", args[1] if len(args) > 1 else None)); return 0
            if cmd == "publish": print(tools.pkg_publish(".")); return 0
            if cmd == "list":
                info = tools.pkg_list()
                print("registry:", ", ".join(info["registry"]) or "(empty)")
                print("installed:", ", ".join(info["installed"]) or "(none)")
                return 0
            if cmd in ("install", "add"):
                print(tools.pkg_install(args[1] if len(args) > 1 else None)); return 0
            if cmd == "update":
                print(tools.pkg_update(args[1] if len(args) > 1 else None)); return 0
            if cmd in ("remove", "rm", "uninstall") and len(args) > 1:
                print(tools.pkg_remove(args[1])); return 0
            print(USAGE, file=sys.stderr); return 2
        if not args: print(USAGE, file=sys.stderr); return 2
        path = next((a for a in args if not a.startswith("--")), None)
        if path is None: print(USAGE, file=sys.stderr); return 2
        if not os.path.exists(path):
            print(f"xvn: file not found: {path}", file=sys.stderr); return 1
        if mode == "fmt":
            source, err = _read_source(path)
            if err is not None: return err
            formatted = tools.format_source(source)
            if "--check" in args:
                if formatted != source: print(f"{path}: needs formatting"); return 1
                print(f"{path}: formatted OK"); return 0
            with open(path, "w", encoding="utf-8") as f: f.write(formatted)
            print(f"{path}: formatted"); return 0
        if mode == "lint":
            source, err = _read_source(path)
            if err is not None: return err
            warnings = tools.lint_source(source, path)
            for w in warnings: print(w)
            print(f"{path}: {len(warnings)} warning(s)")
            return 1 if any(": error:" in w for w in warnings) else 0
        if mode == "debug": tools.debug_run(path, args[1:]); return 0
        if mode == "profile": tools.profile_run(path, args[1:]); return 0
    except ThrowSignal as e:
        print(f"uncaught throw: {_throw_text(e)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1
    return 2
