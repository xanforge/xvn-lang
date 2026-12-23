"""Clean-install verification: module reuse/imports, source packages,
malformed input, sandbox resource isolation (review 2026-12-23).

Answers, with tests: tools run from a clean install; errors/malformed
input are clean (no Python tracebacks); sandbox controls resources
(incl. sleep); .xvn source packages distribute multi-file without
Python changes; programs import/reuse other .xvn modules (nested,
cached/shared state, cycles rejected) on interpreter AND VM.
"""
import json, os, subprocess, sys, tempfile, time, unittest, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from xvn_lang import pkg  # noqa: E402
from xvn_lang.errors import XvnError  # noqa: E402
from xvn_lang.interpreter import Interpreter  # noqa: E402
from xvn_lang.parser import parse  # noqa: E402
from xvn_lang.limits import Limits  # noqa: E402


def cli(args, cwd=None, env_extra=None, timeout=30):
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT  # as if installed; cwd may be elsewhere
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, "-m", "xvn_lang"] + args,
                          cwd=cwd or ROOT, capture_output=True, text=True,
                          timeout=timeout, env=env)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class ModuleReuse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        write(os.path.join(d, "sub/helper.xvn"),
              "fn add(a, b) { return a + b; }\n")
        write(os.path.join(d, "sub/util.xvn"),
              'import "./helper.xvn" as helper;\nlet n = 0;\n'
              "fn double(x) { return helper.add(x, x); }\n"
              "fn counter() { n = n + 1; return n; }\n"
              "fn boom() { return 1 / 0; }\n")
        write(os.path.join(d, "main.xvn"),
              'import "./sub/util.xvn" as util;\n'
              'import "./sub/util.xvn" as util2;\n'
              "print(util.double(21));\nprint(util.counter());\n"
              "print(util2.counter());\n")  # shared state: 1 then 2

    def tearDown(self):
        self.tmp.cleanup()

    def test_nested_import_shared_state_interp_and_vm(self):
        for args in ([os.path.join(self.tmp.name, "main.xvn")],
                     ["vm", os.path.join(self.tmp.name, "main.xvn")]):
            r = cli(args, cwd="/tmp")  # relative to script, not cwd
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.split(), ["42", "1", "2"])

    def test_circular_import_clean_error_not_hang(self):
        write(os.path.join(self.tmp.name, "a.xvn"),
              'import "./b.xvn" as b;\nprint("a");\n')
        write(os.path.join(self.tmp.name, "b.xvn"),
              'import "./a.xvn" as a;\nprint("b");\n')
        r = cli([os.path.join(self.tmp.name, "a.xvn")], timeout=10)
        self.assertEqual(r.returncode, 1)
        self.assertIn("circular import", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_module_error_reports_module_file_and_line(self):
        write(os.path.join(self.tmp.name, "boom.xvn"),
              'import "./sub/util.xvn" as u;\nprint(u.boom());\n')
        r = cli([os.path.join(self.tmp.name, "boom.xvn")])
        self.assertEqual(r.returncode, 1)
        self.assertIn("util.xvn:5", r.stderr)
        self.assertIn("division by zero", r.stderr)


class SourcePackages(unittest.TestCase):
    def test_multifile_package_dir_and_zip_import_both_engines(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            lib = os.path.join(tmp, "mylib")
            write(os.path.join(lib, "xvn.json"), json.dumps(
                {"name": "mylib", "version": "1.2.0", "main": "mylib.xvn",
                 "dependencies": {}}))
            write(os.path.join(lib, "mylib.xvn"),
                  'import "./inner.xvn" as inner;\n'
                  "fn greet(n) { return inner.hi(n); }\n")
            write(os.path.join(lib, "inner.xvn"),
                  'fn hi(n) { return "hi {n}"; }\n')
            app = os.path.join(tmp, "app")
            write(os.path.join(app, "main.xvn"),
                  'import mylib;\nprint(mylib.greet("Xvn"));\n')
            env = {"XVN_HOME": home}
            r = cli(["pkg", "install", lib], cwd=app, env_extra=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            for args in (["main.xvn"], ["vm", "main.xvn"]):
                r = cli(args, cwd=app, env_extra=env)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("hi Xvn", r.stdout)
            # Same package as a .zip source archive, fresh home.
            zpath = os.path.join(tmp, "mylib.zip")
            with zipfile.ZipFile(zpath, "w") as z:
                for fn in ("xvn.json", "mylib.xvn", "inner.xvn"):
                    z.write(os.path.join(lib, fn), fn)
            env2 = {"XVN_HOME": os.path.join(tmp, "home2")}
            r = cli(["pkg", "install", zpath], cwd=app, env_extra=env2)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = cli(["main.xvn"], cwd=app, env_extra=env2)
            self.assertIn("hi Xvn", r.stdout)
            # Remove uninstalls the whole package dir.
            old = os.environ.get("XVN_HOME")
            os.environ["XVN_HOME"] = home
            try:
                pkg.pkg_remove("mylib", app)
            finally:
                if old is None:
                    os.environ.pop("XVN_HOME", None)
                else:
                    os.environ["XVN_HOME"] = old
            self.assertFalse(os.path.exists(os.path.join(home, "lib", "mylib")))


class MalformedInput(unittest.TestCase):
    def assert_clean(self, r, rc):
        self.assertEqual(r.returncode, rc, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_cli_flags_and_binary(self):
        self.assert_clean(cli(["run", "--timeout", "abc", "examples/hello.xvn"]), 2)
        self.assert_clean(cli(["run", "--max-steps", "xyz", "examples/hello.xvn"]), 2)
        self.assert_clean(cli(["run", "--timeout"]), 2)
        self.assert_clean(cli(["run", "--bogus", "examples/hello.xvn"]), 2)
        self.assert_clean(cli(["run", "--timeout", "-1", "examples/hello.xvn"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.xvn")
            with open(bad, "wb") as f:
                f.write(b"\xff\xfe\x00binary")
            self.assert_clean(cli([bad]), 1)
            self.assert_clean(cli(["check", bad]), 1)
            self.assert_clean(cli(["vm", bad]), 1)
            self.assert_clean(cli([tmp]), 1)  # directory

    def test_tools_malformed_and_usage_exit_codes(self):
        ex = os.path.join(ROOT, "examples", "pentest")
        r = cli([os.path.join(ex, "jwt-audit.xvn"), "not.a.jwt"])
        self.assert_clean(r, 1)
        self.assertIn("malformed JWT", r.stdout)
        r = cli([os.path.join(ex, "portscan.xvn")])
        self.assert_clean(r, 2)  # usage
        r = cli([os.path.join(ex, "portscan.xvn"),
                 "256.256.256.256", "--authorized"])
        self.assert_clean(r, 1)
        self.assertIn("invalid host", r.stderr)
        self.assertNotIn("open", r.stdout.split("Scanning")[-1])
        r = cli([os.path.join(ex, "header-audit.xvn"), "notaurl", "--authorized"])
        self.assert_clean(r, 1)
        self.assertIn("http(s) URL", r.stderr)
        r = cli([os.path.join(ex, "web-audit.xvn"),
                 "http://127.0.0.1:99999/", "--authorized"])
        self.assert_clean(r, 1)
        self.assertIn("port", r.stderr)


class SandboxResources(unittest.TestCase):
    def test_sleep_cannot_bypass_timeout(self):
        out = []
        start = time.monotonic()
        with self.assertRaises(XvnError):
            Interpreter('import time; time.sleep(10); print("done");',
                        "<t>", output=out, sandbox=True,
                        limits=Limits.sandbox(timeout=0.3)).run(
                            parse('import time; time.sleep(10);', "<t>"))
        self.assertLess(time.monotonic() - start, 3)

    def test_isolated_kills_loop_and_denies_fs(self):
        with tempfile.TemporaryDirectory() as tmp:
            loop = os.path.join(tmp, "loop.xvn")
            write(loop, "while (true) { let x = 1; }\n")
            r = cli(["run", "--isolated", "--timeout", "1", loop], timeout=20)
            self.assertEqual(r.returncode, 1)
            self.assertIn("timeout", r.stderr)
            fs = os.path.join(tmp, "fs.xvn")
            write(fs, 'import fs; print(fs.read("/etc/passwd"));\n')
            r = cli(["run", "--isolated", "--timeout", "2", fs], timeout=20)
            self.assertEqual(r.returncode, 1)
            self.assertIn("sandbox", r.stderr)
            self.assertNotIn("root:", r.stdout)


if __name__ == "__main__":
    unittest.main()
