import os, sys
sys.setrecursionlimit(100000)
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
  xvn --version         show version
  xvn --help            this help"""

def run_file(path):
    if not os.path.exists(path):
        print(f"xvn: file not found: {path}", file=sys.stderr); return 1
    with open(path, encoding="utf-8") as f: source = f.read()
    interp = Interpreter(source, path, base_dir=os.path.dirname(os.path.abspath(path)))
    try:
        interp.run(parse(source, path)); return 0
    except ThrowSignal as e:
        print(f"{path}:{e.line}:{e.col}: uncaught throw: {stringify(e.value)}", file=sys.stderr); return 1
    except XvnError as e:
        print(e.format(), file=sys.stderr); return 1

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
        return run_file(argv[1])
    if argv[0] in ("vm","dis","c"):
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return run_stage(argv[0], argv[1])
    if argv[0] == "check":
        if len(argv) < 2: print(USAGE, file=sys.stderr); return 2
        return check_file(argv[1])
    return run_file(argv[0])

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
