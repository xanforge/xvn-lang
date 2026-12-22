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
  xvn repl              interactive REPL
  xvn check <file.xvn>  parse/lint only
  xvn vm <file.xvn>     run on bytecode VM (subset)
  xvn dis <file.xvn>    disassemble bytecode
  xvn c <file.xvn>      transpile subset to C (stdout)
  xvn fmt <file.xvn>    format in place (--check to verify only)
  xvn lint <file.xvn>   lint warnings
  xvn debug <file.xvn>  line-trace debugger-lite
  xvn profile <file.xvn> function call profiler
  xvn pkg init|publish|list|install <name>|add <name>
  xvn --version         show version
  xvn --help            this help"""

def run_file(path, script_args=()):
    if not os.path.exists(path):
        print(f"xvn: file not found: {path}", file=sys.stderr); return 1
    with open(path, encoding="utf-8") as f: source = f.read()
    interp = Interpreter(source, path, base_dir=os.path.dirname(os.path.abspath(path)))
    interp._script_args = list(script_args)
    try:
        interp.run(parse(source, path)); return 0
    except ThrowSignal as e:
        print(f"{path}:{e.line}:{e.col}: uncaught throw: {stringify(e.value)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1
    except RecursionError:
        print(f"{path}: error: maximum recursion depth exceeded", file=sys.stderr); return 1

def check_file(path):
    if not os.path.exists(path):
        print(f"xvn: file not found: {path}", file=sys.stderr); return 1
    with open(path, encoding="utf-8") as f: source = f.read()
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

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "repl": return repl()
    if argv[0] in ("--version","-v","version"): print(f"Xvn {__version__}"); return 0
    if argv[0] in ("--help","-h","help"): print(USAGE); return 0
    if argv[0] == "run":
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return run_file(argv[1], argv[2:])
    if argv[0] in ("vm","dis","c"):
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return run_stage(argv[0], argv[1])
    if argv[0] == "check":
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return check_file(argv[1])
    if argv[0] in ("fmt", "lint", "debug", "profile", "pkg"):
        return run_tool(argv[0], argv[1:])
    return run_file(argv[0], argv[1:])

if __name__ == "__main__":
    sys.exit(main())


def run_stage(mode, path):
    if not os.path.exists(path):
        print(f"xvn: file not found: {path}", file=sys.stderr); return 1
    with open(path, encoding="utf-8") as f: source = f.read()
    try:
        program = parse(source, path)
        if mode == "c":
            from .ctranspile import transpile
            print(transpile(program)); return 0
        from .bytecode import compile_program, disassemble, VM
        code = compile_program(program)
        if mode == "dis":
            print(disassemble(code)); return 0
        VM().run(code); return 0
    except ThrowSignal as e:
        print(f"uncaught throw: {stringify(e.value)}", file=sys.stderr); return 1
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
            if cmd in ("install", "add") and len(args) > 1:
                print(tools.pkg_install(args[1])); return 0
            print(USAGE, file=sys.stderr); return 2
        if not args: print(USAGE, file=sys.stderr); return 2
        path = next((a for a in args if not a.startswith("--")), None)
        if path is None: print(USAGE, file=sys.stderr); return 2
        if not os.path.exists(path):
            print(f"xvn: file not found: {path}", file=sys.stderr); return 1
        if mode == "fmt":
            with open(path, encoding="utf-8") as f: source = f.read()
            formatted = tools.format_source(source)
            if "--check" in args:
                if formatted != source: print(f"{path}: needs formatting"); return 1
                print(f"{path}: formatted OK"); return 0
            with open(path, "w", encoding="utf-8") as f: f.write(formatted)
            print(f"{path}: formatted"); return 0
        if mode == "lint":
            with open(path, encoding="utf-8") as f: source = f.read()
            warnings = tools.lint_source(source, path)
            for w in warnings: print(w)
            print(f"{path}: {len(warnings)} warning(s)")
            return 1 if any(": error:" in w for w in warnings) else 0
        if mode == "debug": tools.debug_run(path, args[1:]); return 0
        if mode == "profile": tools.profile_run(path, args[1:]); return 0
    except ThrowSignal as e:
        print(f"uncaught throw: {stringify(e.value)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1
    return 2
