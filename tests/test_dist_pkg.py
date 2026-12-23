"""Distribution + dependency-management tests (v2.1.0)."""
import io, json, os, subprocess, sys, tempfile, unittest, zipfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from xvn_lang import pkg, cli  # noqa: E402
from xvn_lang.errors import XvnError  # noqa: E402


class TestSemver(unittest.TestCase):
    def test_specs(self):
        self.assertTrue(pkg.satisfies("1.4.0", "^1.2.0"))
        self.assertFalse(pkg.satisfies("2.0.0", "^1.2.0"))
        self.assertTrue(pkg.satisfies("0.2.9", "^0.2.0"))
        self.assertFalse(pkg.satisfies("0.3.0", "^0.2.0"))
        self.assertTrue(pkg.satisfies("1.2.9", "~1.2.0"))
        self.assertFalse(pkg.satisfies("1.3.0", "~1.2.0"))
        self.assertTrue(pkg.satisfies("1.5.0", ">=1.0 <2.0"))
        self.assertFalse(pkg.satisfies("2.0.0", ">=1.0 <2.0"))
        self.assertTrue(pkg.satisfies("1.2.7", "1.2.x"))
        self.assertTrue(pkg.satisfies("9.9.9", "*"))
        self.assertTrue(pkg.satisfies("1.2.3", "1.2.3"))
        self.assertFalse(pkg.satisfies("1.2.4", "1.2.3"))


class PkgCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = {k: os.environ.get(k) for k in ("XVN_HOME", "XVN_REGISTRY")}
        os.environ["XVN_HOME"] = os.path.join(self.tmp.name, "home")
        os.environ.pop("XVN_REGISTRY", None)
        self.proj = os.path.join(self.tmp.name, "proj")
        os.makedirs(self.proj)

    def tearDown(self):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def make_pkg(self, name, version, deps=None, body=None):
        d = os.path.join(self.tmp.name, f"{name}-{version}")
        os.makedirs(d)
        with open(os.path.join(d, "xvn.json"), "w") as f:
            json.dump({"name": name, "version": version, "main": "main.xvn",
                       "dependencies": deps or {}}, f)
        with open(os.path.join(d, "main.xvn"), "w") as f:
            f.write(body or f'let version = "{version}";\n')
        pkg.pkg_publish(d)
        return d


class TestInstall(PkgCase):
    def test_resolve_highest_satisfying_and_lock(self):
        self.make_pkg("alpha", "1.0.0")
        self.make_pkg("alpha", "1.4.0")
        self.make_pkg("alpha", "2.0.0")
        pkg.pkg_init(self.proj, "proj")
        out = pkg.pkg_install("alpha@^1.0.0", self.proj)
        self.assertIn("alpha@1.4.0", out)
        lock = json.load(open(os.path.join(self.proj, "xvn.lock.json")))
        self.assertEqual(lock["packages"]["alpha"]["version"], "1.4.0")
        self.assertTrue(lock["packages"]["alpha"]["integrity"].startswith("sha256:"))
        manifest = json.load(open(os.path.join(self.proj, "xvn.json")))
        self.assertEqual(manifest["dependencies"]["alpha"], "^1.0.0")

    def test_transitive_and_reproduce_from_manifest(self):
        self.make_pkg("beta", "1.1.0")
        self.make_pkg("alpha", "1.0.0", deps={"beta": "^1.0.0"})
        pkg.pkg_init(self.proj, "proj")
        out = pkg.pkg_install("alpha", self.proj)
        self.assertIn("transitive", out)
        self.assertTrue(os.path.exists(
            os.path.join(os.environ["XVN_HOME"], "lib", "beta", "main.xvn")))
        import shutil; shutil.rmtree(os.path.join(os.environ["XVN_HOME"], "lib", "beta"))
        pkg.pkg_install(None, self.proj)  # reproduce from manifest+lock
        self.assertTrue(os.path.exists(
            os.path.join(os.environ["XVN_HOME"], "lib", "beta", "main.xvn")))

    def test_cycle_rejected(self):
        self.make_pkg("aaa", "1.0.0", deps={"bbb": "*"})
        self.make_pkg("bbb", "1.0.0", deps={"aaa": "*"})
        with self.assertRaises(XvnError):
            pkg.pkg_install("aaa", self.proj)

    def test_install_local_dir_and_zip_and_remove(self):
        src = self.make_pkg("gamma", "0.3.0")
        pkg.pkg_init(self.proj, "proj")
        self.assertIn("gamma@0.3.0", pkg.pkg_install(src, self.proj))
        zpath = os.path.join(self.tmp.name, "delta.zip")
        d = self.make_pkg("delta", "0.1.0")
        with zipfile.ZipFile(zpath, "w") as z:
            z.write(os.path.join(d, "xvn.json"), "xvn.json")
            z.write(os.path.join(d, "main.xvn"), "main.xvn")
        self.assertIn("delta@0.1.0", pkg.pkg_install(zpath, self.proj))
        pkg.pkg_remove("gamma", self.proj)
        manifest = json.load(open(os.path.join(self.proj, "xvn.json")))
        self.assertNotIn("gamma", manifest["dependencies"])
        self.assertFalse(os.path.exists(
            os.path.join(os.environ["XVN_HOME"], "lib", "gamma")))

    def test_missing_package_errors(self):
        with self.assertRaises(XvnError):
            pkg.pkg_install("nope", self.proj)


class TestCli(unittest.TestCase):
    def test_doctor_and_eval(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.doctor(), 0)
        self.assertIn("doctor: OK", buf.getvalue())
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["-e", 'print(6 * 7);']), 0)
        self.assertEqual(buf.getvalue().strip(), "42")

    def test_unknown_command_suggestion(self):
        self.assertEqual(cli.main(["doctro"]), 2)


class TestZipapp(unittest.TestCase):
    def test_zipapp_runs_standalone_with_bundled_lib(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            dist = os.path.join(tmp, "dist")
            os.makedirs(dist)
            sys.path.insert(0, os.path.join(root, "tools"))
            import build_dist
            old = build_dist.DIST
            build_dist.DIST = dist
            try:
                pyz = build_dist.build_zipapp(os.path.join(dist, "xvn.pyz"))
            finally:
                build_dist.DIST = old
            env = {k: v for k, v in os.environ.items()
                   if k not in ("PYTHONPATH", "XVN_HOME")}
            env["XVN_HOME"] = os.path.join(tmp, "home")
            r = subprocess.run([sys.executable, pyz, "--version"],
                               capture_output=True, text=True, env=env, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Xvn 2.2.0", r.stdout)
            r = subprocess.run(
                [sys.executable, pyz, "-e",
                 'import pentest; print(pentest.hash_id("5d41402abc4b2a76b9719d911017c592"));'],
                capture_output=True, text=True, env=env, cwd=tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("MD5", r.stdout)
            r = subprocess.run([sys.executable, pyz, "doctor"],
                               capture_output=True, text=True, env=env, cwd=tmp)
            self.assertIn("(zipapp)", r.stdout)
            self.assertIn("doctor: OK", r.stdout)


if __name__ == "__main__":
    unittest.main()
