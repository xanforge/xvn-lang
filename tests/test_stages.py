import io, os, subprocess, sys, tempfile, unittest, contextlib, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.join(os.path.dirname(__file__), "..")
from xvn_lang import parse
from xvn_lang.bytecode import compile_program, disassemble, VM, CompileError
from xvn_lang.ctranspile import transpile
def vm_run(src):
    out=[]
    with contextlib.redirect_stdout(io.StringIO()):
        VM(output=out).run(compile_program(parse(src)))
    return out
class TestVM(unittest.TestCase):
    def test_fib_closures_control(self):
        self.assertEqual(vm_run("fn fib(n){if(n<2){return n;} return fib(n-1)+fib(n-2);} print(fib(10));"), ["55"])
        self.assertEqual(vm_run("fn counter(){let n=0; return fn(){n+=1; return n;};} let c=counter(); c(); print(c());"), ["2"])
        self.assertEqual(vm_run("let s=0; for i in range(5){if(i==3){continue;} s+=i;} print(s);"), ["7"])
        self.assertEqual(vm_run('let xs=[3,1,2]; print(xs.sort()); print({a: 5}.a);'), ["[1, 2, 3]","5"])
    def test_typed_annotations(self):
        self.assertEqual(vm_run("let x: int = 5; fn add(a: int) -> int { return a + x; } print(add(2));"), ["7"])
        with self.assertRaises(Exception): vm_run('let x: int = "no";')
    def test_disassembler_and_subset_error(self):
        listing = disassemble(compile_program(parse("let x = 1; print(x);")))
        self.assertIn("STORE_LOCAL", listing); self.assertIn("CALL", listing)
        self.assertEqual(vm_run("class A { hi() { return 1; } } print(A().hi());"), ["1"])  # classes now in VM
        with self.assertRaises(CompileError): compile_program(parse("break;"))
class TestC(unittest.TestCase):
    def test_transpile_and_run(self):
        c = transpile(parse(open(os.path.join(ROOT,"examples/fib.xvn")).read()))
        self.assertIn("long long fib", c)
        if not shutil.which("cc"): self.skipTest("no cc")
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d,"f.c"),"w").write(c)
            subprocess.run(["cc","-O2","-o",os.path.join(d,"f"),os.path.join(d,"f.c")],check=True)
            out = subprocess.run([os.path.join(d,"f")],capture_output=True,text=True).stdout
            self.assertTrue(out.endswith("34\n"))
class TestSelfhostCompiler(unittest.TestCase):
    def test_compile_fib(self):
        r = subprocess.run([sys.executable,"-m","xvn_lang","selfhost/compile_main.xvn","examples/fib.xvn"],
                           cwd=ROOT,capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("MAKE_FUNCTION fib", r.stdout); self.assertIn("CALL 1", r.stdout)
if __name__=="__main__": unittest.main()
