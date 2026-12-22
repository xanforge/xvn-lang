"""Regression tests for AUDIT-2026-12-22 findings."""
import io, os, sys, contextlib, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from xvn_lang import Interpreter, parse, XvnError
from xvn_lang import tools


def run(src):
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        Interpreter(src, "<test>", output=out).run(parse(src, "<test>"))
    return out


class TestRecursionBounds(unittest.TestCase):
    def test_infinite_recursion_clean_error(self):
        with self.assertRaises(XvnError):
            run("fn f(n){ return f(n+1); } print(f(0));")

    def test_deep_but_finite_recursion_still_works(self):
        out = run("fn f(n){ if(n<=0){return 0;} return 1+f(n-1); } print(f(200));")
        self.assertEqual(out, ["200"])

    def test_deeply_nested_source_clean_error(self):
        with self.assertRaises(XvnError):
            parse("print(" + "(" * 5000 + "1" + ")" * 5000 + ");")

    def test_huge_repeat_refused(self):
        with self.assertRaises(XvnError):
            run('print(len("a" * 100000000));')
        self.assertEqual(run('print(len("ab" * 1000));'), ["2000"])


class TestPkgTraversal(unittest.TestCase):
    def test_install_rejects_traversal_names(self):
        for bad in ("../evil", "..", "a/b", "/abs", "a\\b", ".hidden/.."):
            with self.assertRaises(XvnError, msg=bad):
                tools.pkg_install(bad)

    def test_check_pkg_part(self):
        self.assertEqual(tools._check_pkg_part("my-pkg_1.2", "name"), "my-pkg_1.2")
        for bad in ("..", "a..b", "", "-lead", "a b"):
            with self.assertRaises(XvnError, msg=bad):
                tools._check_pkg_part(bad, "name")


if __name__ == "__main__":
    unittest.main()
