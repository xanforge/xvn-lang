"""Benchmark fib(25): tree-walker vs bytecode VM vs transpiled C."""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from xvn_lang import Interpreter, parse
from xvn_lang.bytecode import compile_program, VM
from xvn_lang.ctranspile import transpile
SRC = "fn fib(n) { if (n < 2) { return n; } return fib(n-1) + fib(n-2); } print(fib(25));"
def timed(fn):
    t = time.perf_counter(); fn(); return time.perf_counter() - t
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    tree = timed(lambda: Interpreter(SRC).run(parse(SRC)))
    code = compile_program(parse(SRC))
    vm = timed(lambda: VM().run(code))
c_time = None
with tempfile.TemporaryDirectory() as d:
    cpath, exe = os.path.join(d,"fib.c"), os.path.join(d,"fib")
    open(cpath,"w").write(transpile(parse(SRC)))
    subprocess.run(["cc","-O2","-o",exe,cpath], check=True)
    c_time = timed(lambda: subprocess.run([exe], capture_output=True, check=True))
print(f"fib(25) tree-walker: {tree:.3f}s")
print(f"fib(25) bytecode VM: {vm:.3f}s")
print(f"fib(25) transpiled C: {c_time:.3f}s (incl. process start)")
