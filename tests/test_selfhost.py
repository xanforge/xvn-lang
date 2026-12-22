import os, subprocess, sys, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")
def run(args):
    return subprocess.run([sys.executable, "-m", "xvn_lang"] + args,
                          cwd=ROOT, capture_output=True, text=True, timeout=60)
class TestSelfHost(unittest.TestCase):
    def test_examples_match_reference(self):
        ex = os.path.join(ROOT, "examples")
        for name in sorted(n for n in os.listdir(ex) if n.endswith(".xvn")):
            ref = run([f"examples/{name}"])
            selfhost = run(["selfhost/main.xvn", f"examples/{name}"])
            self.assertEqual(ref.returncode, 0, ref.stderr)
            self.assertEqual(selfhost.returncode, 0, selfhost.stderr)
            self.assertEqual(ref.stdout, selfhost.stdout, name)
    def test_selfhost_files_exist(self):
        for name in ["lexer.xvn","parser.xvn","interpreter.xvn","main.xvn"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT,"selfhost",name)), name)
