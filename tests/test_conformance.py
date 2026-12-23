"""Xvn conformance suite: feature-by-feature cases in tests/conformance/cases/.

Each case is a .xvn program plus a sibling .expected file with its exact
stdout. Header directives in the .xvn file select engines and error cases:

    // conformance: engines=interp,vm,selfhost,c
    // conformance: expect-error=<substring of stderr>

Engines: interp = tree-walking reference (`xvn file.xvn`),
vm = bytecode VM (`xvn vm file.xvn`), selfhost = selfhost/main.xvn running
the case, c = C transpiler output compiled with cc and run.
Cases run in a temp dir (copied case dir) so fs/os cases cannot pollute
the repo. Tooling / CLI / localhost-lab conformance lives in the classes
below the case runner. See CONFORMANCE.md for the pass/fail matrix.
"""
import contextlib
import glob
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CASES = os.path.join(ROOT, "tests", "conformance", "cases")
from xvn_lang import parse  # noqa: E402
from xvn_lang.ctranspile import transpile, CompileError  # noqa: E402
from xvn_lang import tools  # noqa: E402


def discover_cases():
    out = []
    for path in sorted(glob.glob(os.path.join(CASES, "**", "*.xvn"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            src = f.read()
        engines, expect_error = ["interp"], None
        for line in src.splitlines()[:5]:
            if "conformance: engines=" in line:
                engines = line.split("engines=", 1)[1].strip().split(",")
            if "conformance: expect-error=" in line:
                expect_error = line.split("expect-error=", 1)[1].strip()
        expected_path = path[:-4] + ".expected"
        expected = None
        if os.path.exists(expected_path):
            with open(expected_path, encoding="utf-8") as f:
                expected = f.read()
        out.append((os.path.relpath(path, CASES), path, engines, expect_error, expected))
    return out


def run_engine(engine, case_path):
    """Run one case on one engine in an isolated temp copy of its directory."""
    with tempfile.TemporaryDirectory() as d:
        for name in os.listdir(os.path.dirname(case_path)):
            src = os.path.join(os.path.dirname(case_path), name)
            if os.path.isfile(src):
                shutil.copy(src, os.path.join(d, name))
        local = os.path.join(d, os.path.basename(case_path))
        env = dict(os.environ, XVN_HOME=os.path.join(d, "home"),
                   PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""))
        env.pop("XVN_ALLOW_EXEC", None)
        if engine == "c":
            if not shutil.which("cc"):
                return None  # signal skip
            with open(local, encoding="utf-8") as f:
                c_src = transpile(parse(f.read(), local))
            c_path = os.path.join(d, "case.c")
            with open(c_path, "w", encoding="utf-8") as f:
                f.write(c_src)
            exe = os.path.join(d, "case")
            build = subprocess.run(["cc", "-O2", "-o", exe, c_path],
                                   capture_output=True, text=True, timeout=60)
            if build.returncode != 0:
                return build
            return subprocess.run([exe], capture_output=True, text=True,
                                  timeout=30, cwd=d, env=env)
        if engine == "interp":
            cmd = [sys.executable, "-m", "xvn_lang", local]
        elif engine == "vm":
            cmd = [sys.executable, "-m", "xvn_lang", "vm", local]
        elif engine == "selfhost":
            cmd = [sys.executable, "-m", "xvn_lang",
                   os.path.join(ROOT, "selfhost", "main.xvn"), local]
        else:
            raise AssertionError(f"unknown engine {engine}")
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=60, cwd=d, env=env)


class TestConformanceCases(unittest.TestCase):
    def test_case_count(self):
        self.assertGreaterEqual(len(discover_cases()), 50)

    def test_cases(self):
        for rel, path, engines, expect_error, expected in discover_cases():
            for engine in engines:
                with self.subTest(case=rel, engine=engine):
                    if expect_error is None:
                        self.assertIsNotNone(expected, f"{rel}: missing .expected")
                    result = run_engine(engine, path)
                    if result is None:
                        self.skipTest("no cc for C engine")
                    if expect_error is not None:
                        self.assertNotEqual(result.returncode, 0,
                                            f"{rel} [{engine}] should fail: {result.stdout}")
                        self.assertIn(expect_error, result.stderr + result.stdout)
                    else:
                        self.assertEqual(result.returncode, 0,
                                         f"{rel} [{engine}] stderr: {result.stderr}")
                        self.assertEqual(result.stdout, expected,
                                         f"{rel} [{engine}] stdout mismatch")


class LabServer:
    """Localhost HTTP lab (own machine only) for net/http/pentest cases."""

    def __enter__(self):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        self.stop = False

        def serve():
            self.sock.settimeout(0.2)
            while not self.stop:
                try:
                    conn, _ = self.sock.accept()
                except (socket.timeout, TimeoutError):
                    continue
                with conn:
                    conn.recv(4096)
                    conn.sendall(b"HTTP/1.0 200 OK\r\nServer: XvnLab\r\n"
                                 b"X-Content-Type-Options: nosniff\r\n\r\nlab-body")

        self.thread = threading.Thread(target=serve, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *a):
        self.stop = True
        self.sock.close()


def run_src(src, vm=False):
    from xvn_lang import Interpreter
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        if vm:
            from xvn_lang.bytecode import compile_program, VM
            VM(output=out).run(compile_program(parse(src)))
        else:
            Interpreter(src, "<conformance>", output=out).run(parse(src))
    return out


class TestNetHttpPentestLab(unittest.TestCase):
    def test_net_and_http_against_localhost_lab(self):
        with LabServer() as lab:
            src = f'''
import net;
import http;
print(net.port_open("127.0.0.1", {lab.port}, 1.0));
let r = net.http_get("http://127.0.0.1:{lab.port}/");
print(r.status);
print(r.body);
print(net.request("GET", "http://127.0.0.1:{lab.port}/").status);
print(http.get("http://127.0.0.1:{lab.port}/"));
print(http_get("http://127.0.0.1:{lab.port}/"));
let sock = net.connect("127.0.0.1", {lab.port}, 2.0);
sock.send("GET / HTTP/1.0\\r\\n\\r\\n");
print(sock.recv_text(4096).contains("lab-body"));
sock.close();
'''
            self.assertEqual(run_src(src),
                             ["true", "200", "lab-body", "200", "lab-body", "lab-body", "true"])

    def test_net_listen_accept(self):
        # Server side via thread + client socket, all on 127.0.0.1 ephemeral port
        # is not exposed before listen, so use http_serve on a fixed-free port
        # discovered first, then released.
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        src = f'''
import net;
import thread;
let t = thread.spawn(fn() {{
  return net.http_serve({port}, fn(req) {{ return "hi " + req.path; }}, 1);
}});
thread.sleep(0.3);
print(net.http_get("http://127.0.0.1:{port}/xvn").body);
print(t.join());
'''
        self.assertEqual(run_src(src), ["hi /xvn", "1"])

    def test_pentest_authorized_against_localhost_lab(self):
        with LabServer() as lab:
            src = f'''
import pentest;
pentest.authorize(true);
print(pentest.port_scan("127.0.0.1", [{lab.port}, 1], 1.0));
let r = pentest.header_audit("http://127.0.0.1:{lab.port}/");
print(r.status);
print(r.grade);
print(r.missing.contains("content-security-policy"));
print(r.missing.contains("x-content-type-options"));
print(pentest.banner_grab("127.0.0.1", {lab.port}, 1.0).contains("XvnLab"));
'''
            self.assertEqual(run_src(src),
                             [f"[{lab.port}]", "200", "F", "true", "false", "true"])


class TestCSubsetLimits(unittest.TestCase):
    def test_unsupported_constructs_raise_compile_error(self):
        for src in ['class A { hi() { return 1; } } print(A().hi());',
                    'let m = {a: 1}; print(m.a);',
                    'fn c() { let n = 0; return fn() { n += 1; return n; }; } print(c()());',
                    'print(match 1 { 1 => "one", _ => "x" });',
                    'try { throw "x"; } catch (e) { print(e); }']:
            with self.assertRaises(CompileError, msg=src):
                transpile(parse(src))


class TestToolingConformance(unittest.TestCase):
    def cli(self, args, **kw):
        return subprocess.run([sys.executable, "-m", "xvn_lang"] + args,
                              cwd=ROOT, capture_output=True, text=True, timeout=60, **kw)

    def test_cli_surface(self):
        self.assertIn("Xvn " + __import__("xvn_lang").__version__, self.cli(["--version"]).stdout)
        help_out = self.cli(["--help"]).stdout
        for word in ["repl", "check", "vm", "dis", "fmt", "lint", "debug", "profile", "pkg"]:
            self.assertIn(word, help_out)
        self.assertEqual(self.cli(["check", "examples/hello.xvn"]).returncode, 0)
        self.assertEqual(self.cli(["check", "nope.xvn"]).returncode, 1)
        self.assertEqual(self.cli(["bogus.xvn"]).returncode, 1)
        dis = self.cli(["dis", "tests/conformance/cases/08-vm/dis-target.xvn"])
        self.assertEqual(dis.returncode, 0, dis.stderr)
        self.assertIn("MAKE_FUNCTION", dis.stdout)
        self.assertIn("CALL", dis.stdout)
        c_out = self.cli(["c", "examples/fib.xvn"])
        self.assertEqual(c_out.returncode, 0, c_out.stderr)
        self.assertIn("#include <stdio.h>", c_out.stdout)

    def test_repl(self):
        r = self.cli(["repl"], input="let x = 2;\nprint(x * 3);\n"
                                     "fn f(a) {\nreturn a + 1;\n}\nprint(f(1));\nexit\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Xvn " + __import__("xvn_lang").__version__, r.stdout)
        self.assertIn("6", r.stdout)
        self.assertIn("2", r.stdout)

    def test_fmt_idempotent_and_semantic_on_examples(self):
        for path in sorted(glob.glob(os.path.join(ROOT, "examples", "*.xvn"))):
            with open(path, encoding="utf-8") as f:
                src = f.read()
            once = tools.format_source(src)
            self.assertEqual(tools.format_source(once), once, path)
            parse(once, path)  # formatted output still parses
            ref = self.cli([path])
            with tempfile.NamedTemporaryFile("w", suffix=".xvn", delete=False) as f:
                f.write(once)
                tmp = f.name
            try:
                got = self.cli([tmp])
            finally:
                os.unlink(tmp)
            self.assertEqual((ref.returncode, ref.stdout), (got.returncode, got.stdout), path)

    def test_fmt_check_flag_positions(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.xvn")
            with open(path, "w", encoding="utf-8") as f:
                f.write("fn add(a,b){return a+b;}\nprint(add(1,2));\n")
            self.assertEqual(self.cli(["fmt", "--check", path]).returncode, 1)
            self.assertEqual(self.cli(["fmt", path, "--check"]).returncode, 1)
            self.assertEqual(self.cli(["fmt", path]).returncode, 0)
            self.assertEqual(self.cli(["fmt", "--check", path]).returncode, 0)
            self.assertEqual(self.cli([path]).stdout, "3\n")

    def test_lint(self):
        warnings = tools.lint_source(
            "let unused = 5;\nfn f() { return 1; print(2); }\nprint(f());\n")
        self.assertTrue(any("never used" in w for w in warnings))
        self.assertTrue(any("unreachable" in w for w in warnings))
        self.assertEqual(tools.lint_source("let x = 1;\nprint(x);\n"), [])
        errors = tools.lint_source("let x = ;\n")
        self.assertTrue(any(": error:" in w for w in errors))
        with tempfile.NamedTemporaryFile("w", suffix=".xvn", delete=False) as f:
            f.write("let x = 1;\nprint(x);\n")
            path = f.name
        try:
            r = self.cli(["lint", path])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("0 warning(s)", r.stdout)
        finally:
            os.unlink(path)

    def test_pkg_roundtrip_via_cli_and_import(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, XVN_HOME=os.path.join(d, "home"),
                   PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""))
            pkgdir = os.path.join(d, "mypkg")
            os.makedirs(pkgdir)
            r = subprocess.run([sys.executable, "-m", "xvn_lang", "pkg", "init", "mypkg"],
                               cwd=pkgdir, capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(pkgdir, "main.xvn"), "w", encoding="utf-8") as f:
                f.write('fn hello() { return "from mypkg"; }\n')
            for args in (["pkg", "publish"], ["pkg", "list"], ["pkg", "install", "mypkg"]):
                r = subprocess.run([sys.executable, "-m", "xvn_lang"] + args,
                                   cwd=pkgdir, capture_output=True, text=True,
                                   env=env, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                if args[1] == "list":
                    self.assertIn("mypkg@0.1.0", r.stdout)
            old = os.environ.get("XVN_HOME")
            os.environ["XVN_HOME"] = env["XVN_HOME"]
            try:
                self.assertEqual(run_src("import mypkg; print(mypkg.hello());"),
                                 ["from mypkg"])
            finally:
                if old is None:
                    del os.environ["XVN_HOME"]
                else:
                    os.environ["XVN_HOME"] = old

    def test_debug_and_profile(self):
        with tempfile.NamedTemporaryFile("w", suffix=".xvn", delete=False) as f:
            f.write("fn fib(n) { if (n < 2) { return n; } "
                    "return fib(n-1) + fib(n-2); }\nprint(fib(10));\n")
            path = f.name
        try:
            lines = []
            with contextlib.redirect_stdout(io.StringIO()):
                tools.debug_run(path, out=lines.append)
            self.assertTrue(any("fib" in line for line in lines))
            rows = []
            with contextlib.redirect_stdout(io.StringIO()):
                tools.profile_run(path, out=rows.append)
            self.assertTrue(any("fib" in r and "177" in r for r in rows))
            self.assertEqual(self.cli(["debug", path]).returncode, 0)
            self.assertEqual(self.cli(["profile", path]).returncode, 0)
        finally:
            os.unlink(path)

    def test_examples_vm_parity(self):
        for path in sorted(glob.glob(os.path.join(ROOT, "examples", "*.xvn"))):
            ref = self.cli([path])
            vm = self.cli(["vm", path])
            self.assertEqual(ref.returncode, 0, path + ref.stderr)
            self.assertEqual((vm.returncode, vm.stdout), (0, ref.stdout), path)

    def test_selfhost_compiler(self):
        r = self.cli(["selfhost/compile_main.xvn", "examples/fib.xvn"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("MAKE_FUNCTION fib", r.stdout)
        self.assertIn("CALL 1", r.stdout)

    def test_gc_demo_and_vscode_assets(self):
        from xvn_lang.gc_demo import Heap
        heap = Heap()
        a = heap.alloc("root")
        b = heap.alloc("child")
        heap.objects[a]["refs"] = [b]
        heap.alloc("garbage")
        self.assertEqual(heap.collect([a]), 1)
        self.assertEqual(len(heap.objects), 2)
        for path in glob.glob(os.path.join(ROOT, "vscode-xvn", "**", "*.json"),
                              recursive=True):
            with open(path, encoding="utf-8") as f:
                json.load(f)


if __name__ == "__main__":
    unittest.main()
