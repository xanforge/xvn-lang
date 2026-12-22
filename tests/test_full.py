import io, os, shutil, socket, subprocess, sys, tempfile, threading, unittest, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.join(os.path.dirname(__file__), "..")
from xvn_lang import parse
from xvn_lang.interpreter import Interpreter
from xvn_lang.bytecode import compile_program, VM
from xvn_lang.ctranspile import transpile
from xvn_lang import tools


def run(src):
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        Interpreter(src, "<test>", output=out).run(parse(src))
    return out


def vm_run(src):
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        VM(output=out).run(compile_program(parse(src)))
    return out


class LabServer:
    """Localhost HTTP lab for pentest tests (own machine only)."""
    def __enter__(self):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0)); self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        self.stop = False
        def serve():
            self.sock.settimeout(0.2)
            while not self.stop:
                try: conn, _ = self.sock.accept()
                except (socket.timeout, TimeoutError): continue
                with conn:
                    conn.recv(4096)
                    conn.sendall(b"HTTP/1.0 200 OK\r\nServer: XvnLab\r\n"
                                 b"X-Content-Type-Options: nosniff\r\n\r\nlab")
        self.thread = threading.Thread(target=serve, daemon=True)
        self.thread.start()
        return self
    def __exit__(self, *a):
        self.stop = True; self.sock.close()


class TestStdlibExt(unittest.TestCase):
    def test_crypto_bytes_struct(self):
        out = run('''
import crypto; import bytes; import struct;
print(crypto.sha256("abc"));
print(crypto.md5("hello"));
print(crypto.base64_encode("hi"));
print(bytes.hex(crypto.base64_decode("aGk=")));
print(struct.unpack(">IH", struct.pack(">IH", [258, 7])));
print(type(bytes.from_string("x")));
''')
        self.assertEqual(out[0], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(out[1], "5d41402abc4b2a76b9719d911017c592")
        self.assertEqual(out[2:], ["aGk=", "6869", "[258, 7]", "bytes"])

    def test_regex_csv_sqlite(self):
        out = run('''
import regex; import csv; import sqlite;
print(regex.findall("[0-9]+", "a12 b34"));
print(regex.replace("[0-9]", "#", "a1b2"));
print(csv.parse("a,b\\n1,2"));
let db = sqlite.open();
db.execute("CREATE TABLE t (name TEXT, rr REAL)");
db.execute("INSERT INTO t VALUES (?, ?)", ["XAUUSD", 12.5]);
print(db.query("SELECT name FROM t")[0].name);
''')
        self.assertEqual(out, ["[12, 34]", "a#b#", "[[a, b], [1, 2]]", "XAUUSD"])

    def test_os_sys_thread_dns(self):
        out = run('''
import os; import sys; import thread; import dns;
print(os.env("XVN_TEST_ENV", "fallback"));
print(sys.platform == "" ? "empty" : "set");
let t = thread.spawn(fn(x) { return x * 3; }, [7]);
print(t.join());
print(thread.parallel_map(fn(x) { return x + 1; }, [1, 2, 3]));
print(dns.resolve("localhost") == "" ? "empty" : "resolved");
''')
        self.assertEqual(out, ["fallback", "set", "21", "[2, 3, 4]", "resolved"])

    def test_exec_guarded(self):
        out = run('import os; try { os.exec("echo hi"); print("ran"); } catch (e) { print("guarded"); }')
        # XVN_ALLOW_EXEC unset in test env -> guarded
        if os.environ.get("XVN_ALLOW_EXEC") != "1":
            self.assertEqual(out, ["guarded"])


class TestPentest(unittest.TestCase):
    def test_guard_and_hash(self):
        out = run('''
import pentest;
print(pentest.hash_id("5d41402abc4b2a76b9719d911017c592"));
try { pentest.port_scan("127.0.0.1", [80], 0.1); print("ran"); }
catch (e) { print("refused"); }
pentest.authorize(true);
print(pentest.crack_hash("5d41402abc4b2a76b9719d911017c592", ["nope", "hello"], "md5"));
''')
        self.assertEqual(out, ["MD5 (or NTLM)", "refused", "hello"])

    def test_localhost_lab(self):
        with LabServer() as lab:
            out = run(f'''
import pentest;
pentest.authorize(true);
print(pentest.port_scan("127.0.0.1", [{lab.port}, 1], 1.0));
let r = pentest.header_audit("http://127.0.0.1:{lab.port}/");
print(r.status);
print(r.missing.contains("content-security-policy"));
print(pentest.banner_grab("127.0.0.1", {lab.port}, 1.0).contains("XvnLab"));
''')
        self.assertEqual(out, [f"[{lab.port}]", "200", "true", "true"])


class TestVMFull(unittest.TestCase):
    def test_classes_try_match_import(self):
        src = '''
import math;
class Animal { init(name) { this.name = name; } speak() { return this.name + " sounds"; } }
class Dog extends Animal { speak() { return super.speak() + " woof"; } }
print(Dog("Rex").speak());
print(math.sqrt(81));
try { throw Error("boom"); } catch (e) { print(e.message); }
fn risky(x) { if (x < 0) { throw "neg"; } return x; }
try { risky(-1); } catch (e) { print(e); }
print(match 7 { 1 => "one", n => "num {n}" });
'''
        self.assertEqual(vm_run(src), run(src))


class TestCFull(unittest.TestCase):
    def test_strings_lists_functions(self):
        src = '''
fn greet(name: string) -> string { return "Yo, " + name; }
fn squares(n) { let xs = []; for i in range(n) { xs.push(i * i); } return xs; }
print(greet("Xvn"));
print("score {40 + 2}");
let xs = squares(5);
print(xs);
let total = 0;
for x in xs { total += x; }
print(total);
'''
        c = transpile(parse(src))
        self.assertIn("char* greet", c); self.assertIn("XvnList* squares", c)
        if not shutil.which("cc"): self.skipTest("no cc")
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "f.c"), "w").write(c)
            subprocess.run(["cc", "-O2", "-o", os.path.join(d, "f"), os.path.join(d, "f.c")], check=True)
            out = subprocess.run([os.path.join(d, "f")], capture_output=True, text=True).stdout
        self.assertEqual(out, "Yo, Xvn\nscore 42\n[0, 1, 4, 9, 16]\n30\n")


class TestTools(unittest.TestCase):
    def test_fmt_idempotent(self):
        src = 'fn add(a,b){return a+b;}\nlet x=add(1,2);\nif(x>2){print("big");}else{print("small");}\n'
        once = tools.format_source(src)
        self.assertEqual(tools.format_source(once), once)
        self.assertIn("fn add(a, b) {", once)

    def test_lint(self):
        warnings = tools.lint_source("let unused = 5;\nfn f() { return 1; print(2); }\nprint(f());\n")
        self.assertTrue(any("never used" in w for w in warnings))
        self.assertTrue(any("unreachable" in w for w in warnings))

    def test_pkg_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["XVN_HOME"] = os.path.join(d, "home")
            try:
                pkgdir = os.path.join(d, "mypkg"); os.makedirs(pkgdir)
                tools.pkg_init(pkgdir, "mypkg")
                with open(os.path.join(pkgdir, "main.xvn"), "w") as f:
                    f.write('fn hello() { return "from mypkg"; }\n')
                tools.pkg_publish(pkgdir)
                self.assertIn("mypkg@0.1.0", tools.pkg_list()["registry"])
                tools.pkg_install("mypkg", d)
                self.assertIn("mypkg", tools.pkg_list()["installed"])
                out = run('import mypkg; print(mypkg.hello());')
                self.assertEqual(out, ["from mypkg"])
            finally:
                del os.environ["XVN_HOME"]

    def test_debug_profile(self):
        with tempfile.NamedTemporaryFile("w", suffix=".xvn", delete=False) as f:
            f.write("fn fib(n) { if (n < 2) { return n; } return fib(n-1) + fib(n-2); }\nprint(fib(10));\n")
            path = f.name
        try:
            lines = []
            with contextlib.redirect_stdout(io.StringIO()):
                tools.debug_run(path, out=lines.append)
            self.assertTrue(any("fib" in l for l in lines))
            rows = []
            with contextlib.redirect_stdout(io.StringIO()):
                tools.profile_run(path, out=rows.append)
            self.assertTrue(any("fib" in r and "177" in r for r in rows))
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
