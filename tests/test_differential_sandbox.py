"""Differential (interp vs VM, seeded generated programs) + sandbox/limits."""
import os, random, subprocess, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
from xvn_lang.interpreter import Interpreter
from xvn_lang.parser import parse
from xvn_lang.bytecode import compile_program, VM
from xvn_lang.errors import XvnError
from xvn_lang.limits import Limits

def run_interp(src, **kw):
    out = []
    Interpreter(src, "<t>", output=out, **kw).run(parse(src, "<t>"))
    return out

def run_vm(src, **kw):
    out = []
    VM(output=out, **kw).run(compile_program(parse(src, "<t>")))
    return out

def gen_program(rng):
    lines, vars_ = [], []
    for i in range(rng.randint(3, 8)):
        kind = rng.choice(["arith", "str", "list", "loop", "fn", "cond"])
        v = f"v{i}"
        if kind == "arith":
            a, b, c = (rng.randint(-50, 50) for _ in range(3))
            op = rng.choice(["+", "-", "*"])
            lines.append(f"let {v} = ({a} {op} {b}) * {c} - {a}; print({v});")
        elif kind == "str":
            w = rng.choice(["xvn", "warri", "code", "witness"])
            lines.append(f'let {v} = "{w}" + str({rng.randint(0,99)}); print({v}.upper()); print(len({v}));')
        elif kind == "list":
            xs = [rng.randint(-9, 30) for _ in range(rng.randint(1, 6))]
            lines.append(f"let {v} = {xs}; print(sum({v})); print(sorted({v})); print({v}.length);")
        elif kind == "loop":
            n = rng.randint(1, 12)
            lines.append(f"let {v} = 0; for i in range({n}) {{ if (i % 2 == 0) {{ {v} += i; }} }} print({v});")
        elif kind == "fn":
            k = rng.randint(2, 9)
            lines.append(f"fn f{i}(x) {{ return x * {k} + {rng.randint(0,9)}; }} print(f{i}({rng.randint(0,20)}));")
        else:
            n = rng.randint(-5, 20)
            lines.append(f'let {v} = {n} > 10 ? "big" : "small"; print({v});')
        vars_.append(v)
    return "\n".join(lines)

class TestDifferential(unittest.TestCase):
    def test_generated_interp_vs_vm(self):
        rng = random.Random(20261223)
        for i in range(200):
            src = gen_program(rng)
            with self.subTest(i=i):
                self.assertEqual(run_interp(src), run_vm(src), src)

    def test_error_parity(self):
        for src in ["print(1/0);", "print(undefined_x);", "let a=[1]; print(a[5]);"]:
            for runner in (run_interp, run_vm):
                with self.assertRaises(Exception, msg=src):
                    runner(src)

class TestSandbox(unittest.TestCase):
    def assert_denied(self, src):
        with self.assertRaises(XvnError) as cm:
            run_interp(src, sandbox=True)
        self.assertIn("sandbox", str(cm.exception))

    def test_capabilities_denied(self):
        for src in ['import "fs" as fs; print(fs.read("/etc/passwd"));',
                    'import "os" as os; print(os.env("HOME"));',
                    'import "net" as net; print(net.port_open("127.0.0.1", 80));',
                    'import "sqlite" as db; print(db.open());',
                    'print(read_file("/etc/passwd"));',
                    'print(http_get("http://example.com"));',
                    'import "evil.xvn" as e;']:
            self.assert_denied(src)

    def test_allowed_modules_work(self):
        out = run_interp('import "math" as m; import "json" as j; '
                         'print(m.floor(3.7)); print(j.stringify({a: 1}));', sandbox=True)
        self.assertEqual(out, ["3", '{"a": 1}'])

    def test_vm_sandbox_denied(self):
        with self.assertRaises(XvnError):
            run_vm('import "fs" as fs;', sandbox=True)

    def test_step_and_timeout_caps(self):
        with self.assertRaises(XvnError):
            run_interp("while (true) { let x = 1; }",
                       limits=Limits(max_steps=1000))
        with self.assertRaises(XvnError):
            run_interp("while (true) { let x = 1; }",
                       limits=Limits(timeout=0.2))

    def test_allocation_caps(self):
        for src in ['print("a" * 2000000);', 'print(10 ** 100000);',
                    'let xs = range(2000000); print(len(xs));',
                    'let s = "x"; for i in range(30) { s = s + s; } print(len(s));']:
            with self.assertRaises(XvnError, msg=src):
                run_interp(src, sandbox=True)

    def test_output_cap(self):
        with self.assertRaises(XvnError):
            run_interp('for i in range(100000) { print("xxxxxxxxxxxxxxxxxxxx"); }',
                       sandbox=True)

    def test_regex_redos_guard(self):
        with self.assertRaises(XvnError):
            run_interp('import "regex" as re; print(re.test("(a+)+$", "aaaaaaaaaaaaaaaaaaaa!"));',
                       sandbox=True)

    def test_cli_sandbox_and_isolated(self):
        for flags in (["run", "--sandbox"], ["run", "--isolated", "--timeout", "3"]):
            r = subprocess.run([sys.executable, "-m", "xvn_lang"] + flags +
                               ["examples/hello.xvn"], cwd=ROOT,
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("hello", r.stdout)

if __name__ == "__main__":
    unittest.main()
