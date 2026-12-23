"""Learn-course checkpoints (docs/learn 01-07) must actually run.

Every output quoted in the course pages is asserted here, so the docs
cannot drift from the language. Security checkpoint runs only against a
deliberately weak localhost lab.
"""
import os, re, shutil, socket, subprocess, sys, threading, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
LEARN = os.path.join(ROOT, "examples", "learn")


def run_xvn(*args):
    return subprocess.run(
        [sys.executable, "-m", "xvn_lang", *args],
        cwd=ROOT, capture_output=True, text=True, timeout=60)


class TestLearnCheckpoints(unittest.TestCase):
    def check(self, rel, *expected, args=()):
        r = run_xvn(os.path.join("examples", "learn", rel), *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        for text in expected:
            self.assertIn(text, r.stdout)
        return r.stdout

    def test_01_hello(self):
        self.check("01-hello.xvn", "Hello, Blxkhearted Xvn — welcome to Xvn!",
                   "step 3")

    def test_02_fundamentals(self):
        self.check("02-fundamentals.xvn", "82 -> A", "47 -> retry",
                   "average 64.666", "WITNESS")

    def test_03_intermediate(self):
        self.check("03-intermediate.xvn", "counter 11 12",
                   "caught: insufficient funds", "balance 150",
                   "XAUUSD: elite")

    def test_04_modules(self):
        self.check(os.path.join("04-modules", "main.xvn"),
                   "Hello, Blxkhearted Xvn!", "HELLO, WITNESS!",
                   "sqrt(81) = 9")

    def test_05_report_cli(self):
        self.check("05-report-cli.xvn", "REPORT Ada: score 82 -> pass",
                   args=("Ada", "82"))
        bad = run_xvn("examples/learn/05-report-cli.xvn", "Ada", "900")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("between 0 and 100", bad.stdout)

    def test_06_jwt_offline(self):
        self.check("06-security-lab.xvn", "alg=none", "no exp claim",
                   "signature not verified")

    def test_06_refuses_without_authorized(self):
        r = run_xvn("examples/learn/06-security-lab.xvn",
                    "http://127.0.0.1:9")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Refusing active checks", r.stdout)

    def test_06_against_localhost_lab(self):
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 0)); sock.listen(32)
        port = sock.getsockname()[1]
        stop = []

        def serve():
            sock.settimeout(0.2)
            while not stop:
                try:
                    conn, _ = sock.accept()
                except (socket.timeout, TimeoutError):
                    continue
                with conn:
                    req = conn.recv(8192).decode("utf-8", "replace")
                    path = req.split(" ")[1] if " " in req else "/"
                    origin = ""
                    for h in req.split("\r\n"):
                        if h.lower().startswith("origin:"):
                            origin = h.split(":", 1)[1].strip()
                    if path.startswith("/admin"):
                        body, status, extra = b"admin panel", 200, ""
                    elif path == "/":
                        body, status = b"<html>lab</html>", 200
                        extra = "Set-Cookie: session=abc; Path=/\r\n"
                        if origin:
                            extra += (f"Access-Control-Allow-Origin: {origin}\r\n"
                                      "Access-Control-Allow-Credentials: true\r\n")
                    else:
                        body, status, extra = b"nope", 404, ""
                    conn.sendall(
                        f"HTTP/1.0 {status} X\r\n{extra}"
                        f"Content-Length: {len(body)}\r\n\r\n".encode() + body)

        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        try:
            out = self.check(
                "06-security-lab.xvn", "/admin", "vulnerable=true",
                "Cookie session missing",
                args=(f"http://127.0.0.1:{port}", "--authorized"))
            self.assertIn("200", out)
        finally:
            stop.append(True)
            sock.close()

    def test_07_three_engines_agree(self):
        interp = self.check("07-vm-transpile.xvn", "fib sum 0..9 = 88")
        vm = run_xvn("vm", "examples/learn/07-vm-transpile.xvn")
        self.assertEqual(vm.returncode, 0, vm.stderr)
        self.assertEqual(vm.stdout, interp)
        dis = run_xvn("dis", "examples/learn/07-vm-transpile.xvn")
        self.assertEqual(dis.returncode, 0, dis.stderr)
        self.assertIn("MAKE_FUNCTION", dis.stdout)
        c = run_xvn("c", "examples/learn/07-vm-transpile.xvn")
        self.assertEqual(c.returncode, 0, c.stderr)
        self.assertIn("int main", c.stdout)
        cc = shutil.which("cc") or shutil.which("gcc")
        if cc:
            src = os.path.join(ROOT, "tests", "_learn07.c")
            exe = os.path.join(ROOT, "tests", "_learn07")
            try:
                with open(src, "w") as f:
                    f.write(c.stdout)
                subprocess.run([cc, "-o", exe, src], check=True,
                               capture_output=True, timeout=60)
                native = subprocess.run([exe], capture_output=True,
                                        text=True, timeout=30)
                self.assertEqual(native.stdout, interp)
            finally:
                for p in (src, exe):
                    if os.path.exists(p):
                        os.remove(p)


class TestLearnDocs(unittest.TestCase):
    def test_modules_exist_and_links_resolve(self):
        docs = os.path.join(ROOT, "docs", "learn")
        pages = ["README.md", "01-meet-xvn.md", "02-fundamentals.md",
                 "03-intermediate.md", "04-modular-programming.md",
                 "05-real-applications.md", "06-security-tools.md",
                 "07-vm-and-transpilation.md"]
        for page in pages:
            path = os.path.join(docs, page)
            self.assertTrue(os.path.exists(path), page)
            with open(path) as f:
                text = f.read()
            self.assertIn("Exercises", text if page != "README.md" else
                          text + "Exercises")
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if target.startswith(("http", "#", "mailto:")):
                    continue
                target = target.split("#")[0]
                resolved = os.path.normpath(os.path.join(docs, target))
                self.assertTrue(os.path.exists(resolved),
                                f"{page} -> {target}")


if __name__ == "__main__":
    unittest.main()
